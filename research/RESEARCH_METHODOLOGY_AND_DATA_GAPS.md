# Research methodology and data gaps

## Evidence hierarchy
1. Official product label/catalogue and dated official product page.
2. Retailer listing with observed price, selected PIN and timestamp.
3. Individual public consumer review or discussion with original URL.
4. Secondary market research or company-reported market statements.
5. Project assumptions and scenario calculations.

## Current dataset baseline
- 29 product configurations in product dimension.
- 10 price records; not all eligible for protein-cost comparison.
- 50 catalogue records across dated snapshots.
- 150 city/PIN checks, all marked unable to verify.
- 12 provisional sentiment records.
- 12 curated public consumer evidence records.
- 10 CEO problem-map issues.
- 0 authorized automated source feeds configured.

## Known limitations
- Catalogue snapshots are manual; they are not a live product feed.
- Displayed sold-out status is not local inventory evidence.
- Prices are dated observations and may change by location/channel.
- Public posts are self-selected and nonrepresentative; authorship and purchase context may not be independently verifiable.
- Some review text may be attributed ambiguously to a product; preserve the ambiguity.
- No Amul internal sales, margin, inventory, customer cohorts, search logs or repeat-purchase data.
- Competitor prices from secondary studies are directional; same-day SKU-level validation is needed.
- No automated social listening is active. X/Instagram require permitted APIs, embeds or permission-based imports.

## Availability validation protocol
For each check capture: exact SKU, channel, PIN, timestamp, result status, product URL, delivery promise, checkout eligibility and evidence capture. Use statuses: Available; Sold out; Not listed; PIN unsupported; Unable to verify. Never convert a missing listing, blocked page or failed request into “Sold out”.

## Competitor price normalization
Calculate cost per 100 g protein = displayed pack price ÷ (number of servings × protein grams per serving) × 100. Record actual price paid, not just MRP. Align date, shipping, discounts, serving sizes and product type.

## Consumer research protocol
Use a structured codebook: taste, texture, mixability, value, pack size, availability, quality allegation, complaint handling, education and repeat intent. Preserve short exact quotes and links; remove usernames and personal data from published views. A public image should be linked to its original source unless permission to reproduce is explicit.

## Privacy and data governance
Demand submissions are voluntary, require consent, are retained for up to 90 days and have a deletion reference in the backend prototype. Before public launch, complete a privacy/legal review, managed abuse protection, monitoring and a contact channel. PIN codes should only be published in sufficiently aggregated groups.
