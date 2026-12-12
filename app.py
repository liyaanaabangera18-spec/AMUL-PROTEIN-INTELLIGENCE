from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from contextlib import contextmanager, asynccontextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from collections import Counter, defaultdict
from typing import Literal
import sqlite3, json, os, secrets, hashlib, csv, io, uuid, urllib.request, urllib.error, xml.etree.ElementTree as ET, time
from collections import deque

ROOT = Path(__file__).resolve().parent
DB = os.getenv('ACCESS_DB', str(ROOT / 'access.sqlite'))

def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

@contextmanager
def db():
    c = sqlite3.connect(DB, timeout=20)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init():
    with db() as c:
        c.execute('CREATE TABLE IF NOT EXISTS observations (kind TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(kind,id))')
        c.execute('CREATE TABLE IF NOT EXISTS refresh_runs (run_id TEXT PRIMARY KEY, started_at TEXT, finished_at TEXT, status TEXT, sources_checked INTEGER, records_added INTEGER, errors TEXT)')
        c.execute('CREATE TABLE IF NOT EXISTS source_state (source_id TEXT PRIMARY KEY, source_type TEXT, last_attempt TEXT, last_success TEXT, status TEXT, records_added INTEGER DEFAULT 0, error TEXT)')
        for kind, records in json.loads((ROOT / 'seed.json').read_text()).items():
            for i, record in enumerate(records):
                # Version catalogue snapshots so an existing database can append a new
                # dated snapshot without overwriting or hiding its historical evidence.
                seed_id = (('seed-' + str(i)) if record.get('Snapshot ID') == 'NOV26-01' else ('seed-' + str(record.get('Snapshot ID')) + '-' + str(i))) if kind == 'FactCatalogue' and record.get('Snapshot ID') else ('seed-' + str(i))
                c.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?)', (kind, seed_id, json.dumps(record)))

def purge_expired_demand():
    # Retain voluntary demand signals for 90 days, then remove them automatically.
    with db() as c:
        c.execute("DELETE FROM observations WHERE kind='Demand' AND json_extract(payload, '$.date') < ?", (str(date.fromordinal(date.today().toordinal()-90)),))

init()
purge_expired_demand()

# Lightweight single-process guard. Use a managed edge/WAF rate limit for multi-instance production.
_DEMAND_REQUESTS = defaultdict(deque)

def enforce_demand_rate_limit(client_host):
    now = time.monotonic(); q = _DEMAND_REQUESTS[client_host]
    while q and now - q[0] > 600: q.popleft()
    if len(q) >= 5: raise HTTPException(429, 'Submission limit reached. Please try again later.')
    q.append(now)

@asynccontextmanager
async def lifespan(app):
    scheduler = None
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        scheduler = BackgroundScheduler(timezone='UTC')
        scheduler.add_job(purge_expired_demand, 'interval', hours=24, id='access-retention', replace_existing=True, max_instances=1, coalesce=True)
        if os.getenv('ACCESS_SCHEDULER_ENABLED', 'false').lower() == 'true':
            interval = max(1, int(os.getenv('ACCESS_REFRESH_HOURS', '24')))
            scheduler.add_job(refresh_all, 'interval', hours=interval, id='access-refresh', replace_existing=True, max_instances=1, coalesce=True)
        scheduler.start()
    except Exception as exc:
        app.state.scheduler_error = str(exc)
    app.state.scheduler = scheduler
    yield
    if scheduler:
        scheduler.shutdown(wait=False)

app = FastAPI(title='Project ACCESS | Decision Support', version='0.2.0', lifespan=lifespan)

def rows(kind):
    with db() as c:
        return [json.loads(r[0]) for r in c.execute('SELECT payload FROM observations WHERE kind=?', (kind,))]

def source_config():
    try:
        cfg = json.loads(os.getenv('ACCESS_SOURCES_JSON', '[]'))
        if not isinstance(cfg, list): raise ValueError('ACCESS_SOURCES_JSON must be a JSON array')
        return cfg
    except Exception as exc:
        raise RuntimeError(f'Invalid source configuration: {exc}')

def fetch_bytes(url, timeout=20):
    if not url.startswith('https://'):
        raise ValueError('Only HTTPS source URLs are accepted')
    req = urllib.request.Request(url, headers={'User-Agent': 'ProjectACCESS-ResearchBot/0.2 (independent research; contact configured by operator)'})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        if response.status != 200: raise ValueError(f'HTTP {response.status}')
        data = response.read(3_000_000 + 1)
        if len(data) > 3_000_000: raise ValueError('Source response exceeds 3 MB safety limit')
        return data

def parse_source(source, raw):
    stype = source.get('type')
    if stype == 'rss':
        root = ET.fromstring(raw)
        items = root.findall('.//item')
        out = []
        for item in items[:100]:
            get = lambda tag: (item.findtext(tag) or '').strip()
            title, link = get('title'), get('link')
            if not title or not link.startswith('https://'): continue
            out.append({'title': title[:500], 'url': link, 'published': get('pubDate'), 'summary': get('description')[:2000], 'source_id': source['id'], 'collected_at': utcnow(), 'evidence_type': 'public_feed_item'})
        return 'ExternalSignal', out
    if stype == 'csv':
        data = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    elif stype == 'json':
        obj = json.loads(raw.decode('utf-8'))
        data = obj.get(source.get('items_key', 'items'), []) if isinstance(obj, dict) else obj
    else:
        raise ValueError('Supported source types: rss, csv, json')
    if not isinstance(data, list): raise ValueError('Configured JSON item collection is not a list')
    return source.get('kind', 'ExternalSignal'), data[:500]

def refresh_source(source):
    sid = source.get('id')
    if not sid or not source.get('url'): raise ValueError('Each source needs id and url')
    attempt = utcnow()
    with db() as c:
        c.execute('INSERT INTO source_state(source_id,source_type,last_attempt,status,error) VALUES (?,?,?,?,?) ON CONFLICT(source_id) DO UPDATE SET source_type=excluded.source_type,last_attempt=excluded.last_attempt,status=excluded.status,error=NULL', (sid, source.get('type'), attempt, 'running', None))
    try:
        kind, incoming = parse_source(source, fetch_bytes(source['url']))
        added = 0
        with db() as c:
            if kind == 'FactPricing':
                mapping = source.get('field_map', {})
                known_skus = {r['SKU'] for r in rows('DimSKU')}
                for item in incoming:
                    try:
                        sku = str(item[mapping['sku']]); observed = date.fromisoformat(str(item[mapping['date']])[:10])
                        units = int(item[mapping['units']]); price = float(item[mapping['price']]); protein = float(item[mapping['protein_per_unit']])
                        source_url = str(item.get(mapping.get('source_url', ''), source['url'])) if mapping.get('source_url') else source['url']
                        if sku not in known_skus or observed > date.today() or min(units, price, protein) <= 0 or not source_url.startswith('https://'): continue
                        record = {'SKU': sku, 'Date': str(observed), 'Units': units, 'PriceINR': price, 'ProteinPerUnit': protein, 'Eligible': 1, 'SourceURL': source_url, 'PriceBasis': 'Automated source observation', 'CollectedAt': utcnow(), 'SourceID': sid}
                        oid = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
                        cur = c.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?)', (kind, oid, json.dumps(record)))
                        added += cur.rowcount
                    except (KeyError, ValueError, TypeError):
                        continue
            else:
                for item in incoming:
                    if not isinstance(item, dict): continue
                    record = {**item, 'SourceID': sid, 'CollectedAt': utcnow()}
                    oid = hashlib.sha256((sid + json.dumps(item, sort_keys=True, default=str)).encode()).hexdigest()
                    cur = c.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?)', (kind, oid, json.dumps(record, default=str)))
                    added += cur.rowcount
            c.execute('UPDATE source_state SET last_success=?,status=?,records_added=?,error=NULL WHERE source_id=?', (utcnow(), 'success', added, sid))
        return {'source_id': sid, 'status': 'success', 'records_seen': len(incoming), 'records_added': added}
    except Exception as exc:
        with db() as c:
            c.execute('UPDATE source_state SET status=?,error=? WHERE source_id=?', ('error', str(exc)[:500], sid))
        return {'source_id': sid, 'status': 'error', 'records_seen': 0, 'records_added': 0, 'error': str(exc)[:500]}

def refresh_all():
    started = utcnow(); run_id = uuid.uuid4().hex[:20]
    config = [s for s in source_config() if s.get('enabled', False)]
    results = [refresh_source(s) for s in config]
    errors = [r for r in results if r['status'] != 'success']
    status = 'not_configured' if not config else ('success' if not errors else ('partial' if len(errors) < len(results) else 'error'))
    with db() as c:
        c.execute('INSERT INTO refresh_runs VALUES (?,?,?,?,?,?,?)', (run_id, started, utcnow(), status, len(config), sum(r['records_added'] for r in results), json.dumps(errors)))
    return {'run_id': run_id, 'status': status, 'sources_checked': len(config), 'records_added': sum(r['records_added'] for r in results), 'results': results, 'note': 'No sources are configured. Add permitted source connectors before enabling scheduled refresh.' if not config else None}

@app.get('/health')
def health():
    return {'status': 'ok', 'storage': 'SQLite persistent volume' if DB.startswith('/var/data/') else 'SQLite local file', 'scheduler_enabled': os.getenv('ACCESS_SCHEDULER_ENABLED', 'false').lower() == 'true', 'automated_refresh_configured': bool([s for s in source_config() if s.get('enabled')]), 'version': app.version}

@app.get('/refresh/status')
def refresh_status():
    with db() as c:
        states = [dict(r) for r in c.execute('SELECT * FROM source_state ORDER BY source_id')]
        runs = [dict(r) for r in c.execute('SELECT * FROM refresh_runs ORDER BY started_at DESC LIMIT 10')]
    return {'sources': states, 'recent_runs': runs, 'configured_sources': len([s for s in source_config() if s.get('enabled')]), 'latest_observation_dates': {'pricing': max([str(r.get('Date')) for r in rows('FactPricing') if r.get('Date')], default=None), 'catalogue': max([str(r.get('Retrieval date')) for r in rows('FactCatalogue') if r.get('Retrieval date')], default=None)}, 'freshness_note': 'Historical seed data is not a live refresh. A successful source run and source timestamp are required to call data current.'}

@app.post('/refresh')
def manual_refresh(x_admin_token: str = Header(default='')):
    token = os.getenv('ACCESS_ADMIN_TOKEN')
    if not token or not secrets.compare_digest(token, x_admin_token): raise HTTPException(403, 'Admin authorization required')
    return refresh_all()

@app.get('/market')
def market():
    sku = {r['SKU']: r for r in rows('DimSKU')}; latest = {}
    for r in rows('FactPricing'):
        if r.get('Eligible') != 1 or not r.get('ProteinPerUnit') or not r.get('Units'): continue
        k = r['SKU']; prev = latest.get(k)
        if prev and prev['Date'] > r['Date']: continue
        latest[k] = {**sku.get(k, {}), **r, 'cost_per_gram': round(r['PriceINR'] / (r['Units'] * r['ProteinPerUnit']), 4), 'age_days': (date.today() - date.fromisoformat(r['Date'])).days}
    return list(latest.values())

@app.get('/summary')
def summary():
    s = rows('FactSentiment'); city = rows('CityChecks'); cat = rows('FactCatalogue'); last = max((r['Retrieval date'] for r in cat), default=''); cat = [r for r in cat if r['Retrieval date'] == last]; valid = [r for r in city if r['Status'] in ('Available', 'Sold out')]; sold = sum(r['Status'] == 'Sold out' for r in valid)
    return {'catalogue_date': last, 'catalogue_count': len(cat), 'catalogue_sold_out': sum(str(r['Display status']).lower() == 'sold out' for r in cat), 'local_checks': len(city), 'valid_local_checks': len(valid), 'local_stockout_rate': sold / len(valid) if valid else None, 'consumer_records': len(s), 'availability_mentions': sum(r['Availability'] == 1 for r in s), 'value_mentions': sum(r['Value praise'] == 1 for r in s), 'consumer_status': 'provisional; nonrepresentative'}

@app.get('/recommendations')
def recommendations():
    s = summary(); out = []
    def add(id, action, evidence, kpi, gate): out.append(dict(id=id, action=action, evidence=evidence, kpi=kpi, decision_gate=gate))
    if not s['valid_local_checks']: add('baseline', 'Audit exact SKU and pincode availability before expanding distribution', f"0 verified local checks of {s['local_checks']}", 'Valid check coverage', 'Obtain repeated valid observations; do not infer stockouts from missing data')
    if s['catalogue_sold_out']: add('stock', 'Investigate catalogue stock signals', f"{s['catalogue_sold_out']} sold-out listings on {s['catalogue_date']}", 'Verified local stockout rate', 'Confirm local inventory and internal replenishment data')
    if s['availability_mentions']: add('access', 'Pilot product finder and restock notifications', f"{s['availability_mentions']} of {s['consumer_records']} provisional records mention access", 'Search-to-purchase conversion', 'Controlled pilot with verified inventory')
    if s['value_mentions']: add('value', 'Test value-led communication and existing entry packs', f"{s['value_mentions']} of {s['consumer_records']} provisional records praise value", 'Incremental contribution', 'Positive incremental contribution versus control')
    return out

class Pilot(BaseModel):
    reach: int = Field(gt=0); uplift_pp: float = Field(ge=0, le=100); order_value: float = Field(gt=0); margin_pct: float = Field(gt=0, le=100); cost: float = Field(ge=0)
@app.post('/pilot')
def pilot(p: Pilot):
    orders = p.reach * p.uplift_pp / 100; revenue = orders * p.order_value; contribution = revenue * p.margin_pct / 100
    return dict(incremental_orders=orders, revenue=revenue, net_contribution=contribution-p.cost, break_even_uplift_pp=p.cost/(p.reach*p.order_value*p.margin_pct/100)*100, assumption='Illustrative; no cannibalization')

class Price(BaseModel):
    sku: str; observed_on: date; units: int = Field(gt=0); price: float = Field(gt=0); protein_per_unit: float = Field(gt=0); source_url: str
@app.post('/observations/price')
def ingest(p: Price, x_admin_token: str = Header(default='')):
    token = os.getenv('ACCESS_ADMIN_TOKEN')
    if not token or not secrets.compare_digest(token, x_admin_token): raise HTTPException(403, 'Admin authorization required')
    if p.sku not in {r['SKU'] for r in rows('DimSKU')} or p.observed_on > date.today() or not p.source_url.startswith('https://'): raise HTTPException(422, 'Invalid SKU, date or source')
    r = dict(SKU=p.sku, Date=str(p.observed_on), Units=p.units, PriceINR=p.price, ProteinPerUnit=p.protein_per_unit, Eligible=1, SourceURL=p.source_url, PriceBasis='Authorized manual observation', CollectedAt=utcnow())
    oid = hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()
    with db() as c: c.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?)', ('FactPricing', oid, json.dumps(r)))
    return {'accepted': True}

class Demand(BaseModel):
    sku: str; pincode: str = Field(pattern=r'^[1-9][0-9]{5}$'); budget: int = Field(ge=1, le=100000); barrier: Literal['Unavailable','Too expensive','Pack too large','Unaware of seller','Taste concern','None']; intent: Literal['Within 7 days','Within 30 days','Exploring']; consent: bool; submission_id: str = Field(min_length=20, max_length=64)
@app.post('/demand', status_code=201)
def demand(p: Demand, request: Request):
    enforce_demand_rate_limit(request.client.host if request.client else 'unknown')
    if not p.consent: raise HTTPException(422, 'Consent required')
    if p.sku not in {r['SKU'] for r in rows('DimSKU') if r['Brand'] == 'Amul'}: raise HTTPException(422, 'Unknown Amul SKU')
    purge_expired_demand()
    r = p.model_dump(); r.pop('consent'); r.pop('submission_id'); r['date'] = str(date.today())
    with db() as c:
        result = c.execute('INSERT OR IGNORE INTO observations VALUES (?,?,?)', ('Demand', p.submission_id, json.dumps(r)))
        if not result.rowcount: raise HTTPException(409, 'Submission already received')
    return {'accepted': True, 'deletion_reference': p.submission_id, 'retention_days': 90}

@app.delete('/demand/{deletion_reference}')
def delete_demand(deletion_reference: str):
    if len(deletion_reference) < 20 or len(deletion_reference) > 64: raise HTTPException(404, 'Submission not found')
    with db() as c:
        cur = c.execute("DELETE FROM observations WHERE kind='Demand' AND id=?", (deletion_reference,))
    if not cur.rowcount: raise HTTPException(404, 'Submission not found or already deleted')
    return {'deleted': True}

@app.get('/opportunities')
def opportunities():
    groups = defaultdict(list)
    for r in rows('Demand'): groups[(r['sku'], r['pincode'])].append(r)
    out = []
    for (sku, pin), rs in groups.items():
        if len(rs) < 5: continue
        barriers = Counter(r['barrier'] for r in rs); n = len(rs); blocked = barriers['Unavailable']; near = sum(r['intent'] != 'Exploring' for r in rs)
        out.append(dict(sku=sku, pincode=pin, submissions=n, availability_reports=blocked, near_term_intent=near, barriers=dict(barriers), score=None, action='Audit local inventory and test distribution' if blocked >= 3 else 'Investigate dominant purchasing barrier', gate='Require independent repeated availability checks and controlled pilot; submissions are not verified unique people'))
    return {'total_submissions': len(rows('Demand')), 'groups': out, 'minimum_group_size': 5, 'status': 'Exploratory self-reported demand; no validated opportunity scores'}
@app.get('/products')
def products(): return [r for r in rows('DimSKU') if r['Brand'] == 'Amul']
@app.get('/')
def home(): return FileResponse(ROOT / 'index.html')
