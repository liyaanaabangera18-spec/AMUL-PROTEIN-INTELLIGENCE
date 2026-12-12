# Project ACCESS — Day 28 release notes

**Build date:** 12 December 2026  
**Target public research beta:** 13 December 2026

## Release changes

- Improved the landing page and separated Consumer Portal, Management Intelligence and Pilot Economics.
- Added management evidence cards for catalogue flags, local-check coverage, provisional consumer records and access mentions.
- Added an explicit decision pathway: improve discovery of existing entry packs, verify exact SKU/PIN availability, then validate with consented demand and controlled pilots.
- Added 90-day demand-record retention, scheduled cleanup, user-initiated deletion by private reference and a basic per-client submission rate limit.
- Added a standalone privacy notice.
- Updated health reporting to identify local-file versus persistent-volume SQLite.

## Verification

- Python compilation passed.
- Test suite: **12/12 passed**.
- JavaScript syntax check passed.
- HTTP smoke checks passed for `/health`, `/summary`, `/products`, `/market`, `/opportunities`, `/recommendations`, `/refresh/status` and `/`.
- Demand submission accepted with consent; deletion reference returned; deletion endpoint removed the record.
- Admin refresh rejected unauthenticated request (403) and accepted valid admin token (200).
- Current seed baseline: 25 Amul catalogue configurations; 6 priced comparison records; 0/150 valid local availability checks; 12 provisional consumer records; 0 configured automatic source feeds.

## Launch boundary

This is a Research Beta, not an Amul-endorsed or production-scale system. No authorized live product, local inventory, quick-commerce, social listening or sentiment feed is configured. The scheduled connector architecture is present but remains inactive without permitted source URLs and credentials. Historical data is dated and explicitly labelled.

## Remaining external dependencies

1. Create or provide the correct dedicated GitHub repository; the connected GitHub account currently exposes only `WHOFIX` and `COGENTIX`, neither of which is this project.
2. Connect the Render hosting account and deploy the Docker service with persistent storage and private environment variables.
3. Add permitted source feeds only after confirming access rights and stable schemas.
4. Before broad public collection, add managed edge-level rate limiting/bot protection, monitoring and a documented contact channel; complete formal privacy/legal review.

## Release decision

**Code package: ready for controlled Research Beta testing. Public URL: not deployed. Live intelligence: not active.** The build must not be represented as publicly launched until the hosting provider confirms a successful deployment and the live URL passes the smoke checks.
