# Project ACCESS — Amul Protein Intelligence

**Research beta | Business analytics | Consumer accessibility**

Project ACCESS examines how Amul can move from affordable protein products to more accessible protein products: easy to discover, locate, purchase, and repeat-purchase.

## Strategic framework

- **A — Assortment visibility:** make the right products and pack sizes easier to discover.
- **C — Channel expansion:** assess where consumers can find the portfolio across channels.
- **C — Consumer discovery:** understand awareness, product discovery, and purchase barriers.
- **E — Entry-pack accessibility:** evaluate existing lower-upfront-cost packs before recommending new formats.
- **S — Stock intelligence:** distinguish catalogue status from verified local orderability.
- **S — Service and satisfaction:** learn from consented consumer feedback and service signals.

## What the evidence says — and does not say

The research combines catalogue snapshots, pack-price calculations, a small provisional consumer-feedback sample, and a structured local availability-check design.

Important limitations are built into the interpretation:

- A catalogue listing or catalogue-level sold-out flag is **not** proof of stock availability or a stockout in a particular city or PIN code.
- The planned 150 product/city/channel checks did not produce verified local orderability evidence in the consolidated dataset. They must not be presented as 150 stockouts.
- Consumer and social observations are exploratory, small-sample, and non-representative. They are not estimates of all Amul consumers.
- No live retailer inventory, social listening, or external data feed is configured in this research beta.

## Research beta scope

The intended application includes:
1. Consumer demand/feedback submission with a clear consent notice and limited retention.
2. Management intelligence views for catalogue, pricing, availability evidence, and consumer signals.
3. Pilot economics and operational recommendations.

The pilot sequence is deliberately conservative: improve discovery of existing entry packs, verify exact SKU-by-PIN availability, then test controlled channel and replenishment interventions against a measured baseline.

## Run locally

Requirements: Python 3.11 or newer.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

On Windows, `START_PROJECT_ACCESS.bat` is provided as a convenience launcher.

## Deployment

A Render Blueprint file (`render.yaml`) is included in the release package. Deployment still requires publishing the complete application source, connecting the repository to the hosting provider, setting private environment variables, and validating the deployed service. Do not treat this repository README or the research package alone as proof of a live deployment.

## Privacy and data handling

The application release includes a privacy notice, 90-day demand-submission retention, a deletion route using the private deletion reference returned at submission, and basic request throttling. These controls are appropriate for a limited research beta, not a substitute for a production security/privacy review. Do not submit personal or sensitive information.

## Project status

The repository is being prepared for a public research-beta release. The complete application package and public deployment must be independently verified before the project is described as live.

See `DAY28_RELEASE_NOTES.md` and `PRIVACY_NOTICE.md` in the release package for further details.
