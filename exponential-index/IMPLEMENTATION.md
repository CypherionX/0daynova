# Exponential Index implementation plan

## Existing environment

0DayNova is a framework-free static site deployed by a Cloudflare Workers Git integration. GitHub Actions already maintains the news page. There is no repository-defined server authentication, database binding, or Cloudflare account credential. Existing course completion records are browser-local and are not administrator authentication.

## Architecture and phases

1. **Foundation:** add an independent public dashboard and navigation entry; register all twenty requested research categories; load a small set of real, attributed datasets. Store normalized records in SQLite using a D1-compatible schema and publish a static, versioned JSON read model. Preserve the existing deployment.
2. **Automation:** daily GitHub Actions ingestion with cache validators, conservative request pacing, bounded retries, validation, deduplication, and immutable dataset revisions. Weekly modeling and monthly report drafts use the same pipeline. Failures keep the last good observations and are visible in status records.
3. **Research intelligence:** compare linear, exponential, fixed-ceiling logistic and Gompertz candidates using rolling-origin holdouts. Publish model errors, withheld cases, conditional prediction intervals only where supported, and clearly subjective constraint scenarios. Keep progress and harm indices separate and expose missing coverage and sensitivity.
4. **Publication:** render source-linked research, a breakthrough timeline, evidence-labeled convergence relationships, an immutable prediction registry, and an approved report archive. Generate monthly report candidates deterministically from validated data; require an explicit editorial review record before publication. Provide CSV, shareable views, SVG export, and print-to-PDF.
5. **Operations:** provide a protected optional Cloudflare Worker research API, D1 schema, admin UI, Access JWT verification, validation, rate limits, audit logging, and deployment instructions. Activation requires the owner's D1/Access configuration; never treat an unconfigured service as running. GitHub review and authenticated workflow dispatch provide the initial publication control.

## Initial source selection

- **Epoch AI:** official downloadable notable-model CSV; attribution license described by Epoch; fetch tested. Derive annual reported maxima for training compute and parameter count. These are non-exhaustive model database statistics and estimates, not direct measures of intelligence.
- **World Bank WDI:** official v2 JSON API; default CC BY 4.0 subject to indicator-specific metadata; fetch tested. Register annual world indicators for renewable electricity, research spending, broadband, and output per worker. These are contextual measures or proxies, not a universal technology score. Retain each source's actual observation year and API update metadata.
- **FBI IC3:** official annual report. Start with a human-readable, source-documented manual import of the two rounded annual headline losses totals in the 2024 report. Rounded reported totals are explicitly labeled. Do not call these all cybercrime losses or daily observations. A later report requires review before import.
- **Crossref:** publication metadata discovery only, subject to its public API policy. Store title, DOI, publication date, and link; do not republish article text. Discovery records are not verified breakthroughs and cannot automatically create causal claims.

Other requested providers remain in the onboarding registry until a supported method and reuse conditions have been reviewed. An official website is not evidence that a working integration exists.

## Acceptance checks

- Re-run initial adapters against public endpoints and inspect returned schema and provenance.
- Verify forecasting thresholds, bounded metrics, rolling holdouts, sparse/missing series, positive-only growth calculations, and immutable revisions.
- Verify manual import validation and explicit report approval; inject untrusted strings into tests and ensure text-only rendering.
- Test category/date/scenario filters, log scale handling, exports, navigation, chart keyboard access, and mobile overflow in a real browser.
- Test admin authorization failure, missing configuration, input restrictions, and publication audit requirements. No insecure fallback login.
- Run existing course tests and local-link checks. Publish only after the data and public UI pass; report deployment-only limitations explicitly.

## Operational boundaries

No paid service, API subscription, active cybersecurity probing, or external LLM is required. Research collection is read-only. External documents supply data, never executable instructions. Mathematics coverage is limited to benign research metadata; no cryptanalytic algorithms, cryptographic hardness assessment, or key-recovery workflows are developed by this platform.

## Implementation status

Public dashboard, tested initial adapters, immutable dataset/model/prediction archives, model comparisons, qualitative convergence map, risk coverage, report drafts and explicit review release are implemented. Daily/weekly/monthly GitHub workflows are supplied. The optional Access/D1 workbench and tests are implemented but cannot be activated or verified without account configuration. Source expansion, comprehensive category coverage, validated acceleration measurement and automatic D1-to-public reconciliation remain future research work. See OPERATIONS.md for exact operating boundaries.
