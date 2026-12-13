# Where Is My Protein? — Amul Protein Intelligence

## What changed
- Expanded the Amul consumer selector to 25 catalogue configurations and added a 12 Dec 2026 official-catalogue snapshot while retaining the 26 Nov 2026 snapshot. The new snapshot is a manual research capture, not a live connector.
- Added Day 27 launch-readiness review and API tests.
- Added source registry and adapters for HTTPS RSS, CSV and JSON feeds.
- Added idempotent historical ingestion, refresh-run logging and per-source health/freshness.
- Added protected manual refresh endpoint (`POST /refresh`).
- Added optional APScheduler refresh (`ACCESS_SCHEDULER_ENABLED=true`, `ACCESS_REFRESH_HOURS=24`).
- Added `/refresh/status` and management UI freshness cards.
- Added GitHub Actions scheduled refresh workflow, Dockerfile and Render deployment blueprint.

## Run locally
Python 3.10+:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set environment variables in your shell. Do not commit real secrets. Run:

```bash
uvicorn app:app --reload
```

On Windows, you can also double-click `START_PROJECT_ACCESS.bat`. Open http://127.0.0.1:8000 and API docs at /docs.

## Configure a source
Set `ACCESS_SOURCES_JSON` to a JSON array. Supported types:
- `rss`: public RSS/Atom-like RSS 2.0 feeds, stored as external signals.
- `csv`: CSV with header row.
- `json`: JSON array, or object containing `items` (configurable using `items_key`).

For price feeds, set `kind` to `FactPricing` and map source field names with `field_map` (`sku`, `date`, `units`, `price`, `protein_per_unit`; optional `source_url`). The SKU must exist in the product dimension. Only HTTPS URLs are accepted. Configure only sources whose terms and access permissions allow automated retrieval. Do not bypass login, paywalls, CAPTCHAs, rate limits or platform restrictions. Instagram/X and quick-commerce sources may require official APIs or manual evidence imports.

No live source is enabled by default. `sources.example.json` is a template, not a working data source. Therefore this release does not claim fresh market prices or real-time inventory until an authorized source is configured and its first successful run is visible at `/refresh/status`.

## Scheduled refresh
Option A: set `ACCESS_SCHEDULER_ENABLED=true` on a persistent always-on host. Option B: configure the GitHub Actions workflow with repository variable `ACCESS_API_URL` and secret `ACCESS_ADMIN_TOKEN`. Workflow calls the protected `/refresh` endpoint daily at 02:17 UTC. Do not enable both without a reason.

## Deployment
`Dockerfile` and `render.yaml` provide a starting Render deployment. A persistent disk is configured because SQLite on an ephemeral filesystem would lose submissions and history on restart. Render plan and pricing can change; verify before deployment. Configure `ACCESS_ADMIN_TOKEN` and `ACCESS_SOURCES_JSON` privately in the host dashboard. Keep the disk mounted at `/var/data`.

## Important production limitations
- SQLite is suitable for this initial single-instance release; migrate to managed PostgreSQL before scaling multiple instances or high public traffic.
- Public demand submissions still need production rate limiting, abuse controls, privacy notice/retention/deletion workflow and operational monitoring before broad public launch.
- PIN codes are sensitive location signals; restrict access and publish only sufficiently aggregated results.
- RSS headlines are signals, not validated consumer sentiment. No automated sentiment classification is represented as verified truth.
- Availability cannot be inferred from missing listings or failed fetches. Inventory needs explicit, location-specific evidence.
- Recommendations are exploratory and must be validated with Amul/internal data and controlled pilots.

## Day 27 release note
See `DAY27_LAUNCH_READINESS.md` for the evidence baseline, test results, launch blockers and recommended research-beta wording.


## CEO problem map and voice of customer
The deployed dashboard now includes:
- **Voice of customer:** short verbatim excerpts from public consumer discussions, dates, platform, issue theme and links to the original posts. One customer-submitted image is shown with a clear allegation/evidence disclaimer; other image-rich posts link to the original thread so the full image context and authorship remain visible.
- **CEO problem map:** ten issue areas connected to the available evidence, evidence maturity, accountable business function, recommended action and KPI.
- **Evidence discipline:** public social posts are qualitative signals, not representative survey results or proof of systemic defects. Customer allegations are not treated as verified product failures. The 150 local availability checks remain unverified.
- **Platform limitations:** X and Instagram content should be collected through permitted official embeds/APIs or permission-based imports. Do not bypass login, platform restrictions or rate limits. No live social listening feed is configured in this research beta.
