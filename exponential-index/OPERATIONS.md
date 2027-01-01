# Operating the Exponential Index

## Using the workbench without writing code

The protected workbench now opens on **Start here**, with counts and a three-step routine: check flagged data, review a draft and deliberately release a reviewed report. The main interface uses labeled forms rather than a raw JSON editor.

- **Data checks:** read the plain-language explanation and original source before deciding whether a correction is warranted. The research-spending feed is withheld because values exceed its percentage bounds; do not widen the bounds to suppress the issue.
- **Review reports:** read saved drafts, record evidence-check notes and confirm the source review before recording approval. The empty state explains that scheduled drafts must first be downloaded from research workflow artifacts and uploaded here. Uploading is a private draft copy, not publication. Recording approval is also separate from the public release workflow.
- **Sources:** search the catalog, edit details or register a source for review. This does not create or change an automatic data adapter.
- **Measurements:** define what is measured, the exact units, category, source and physical bounds. Existing metric meanings and units require a new identifier to change.
- **Import data:** select a measurement, inspect the saved units and bounds, enter a source URL and reuse permission, paste or load two CSV columns (year,value), and explain your verification. The form checks the current private dataset version before saving and preserves earlier versions. Public charts do not update from this private import automatically.
- **Activity:** inspect human-readable saved actions and registered predictions. Lists show up to 300 records per type, with newest jobs, reports, audit entries and predictions first.

Most days the owner does not need to add sources or import values. Begin with Data checks and review a monthly report when one exists. Workbench data is an imported/staged snapshot, not a live mirror of every scheduled public update. Public release still uses the reviewed repository workflow.


## First-run initialization through the protected admin page

After configuring D1 and the four Access/runtime variables, visit `https://0daynova.cypherionx.workers.dev/exponential-index/admin` and sign in using the allowed Cloudflare account. A new or empty database displays the deployed snapshot ID, date and record counts with an **Initialize research database** button. Clicking it sends an authenticated same-origin POST. It creates the canonical tables and imports the packaged sources, registered metrics, immutable dataset/model/prediction history, publications and existing report approvals. It never generates a report approval or changes the public dashboard.

Schema and seed writes share a single D1 batch transaction. Failure rolls back the initialization; retries preserve existing rows and a completed setup is detected. The audit record identifies the authenticated administrator and source snapshot. A changed snapshot requires reloading the setup preview. No public setup endpoint, account API token, pasted SQL or browser-stored admin password is used. The initial owner sign-in and initialization remain actions for the owner; deployment alone does not mark the remote database initialized.

`server/setup-schema.mjs` is generated from `schema.sql` by `python scripts/build_setup_schema.py`; use `--check` to detect drift. The tests exercise rollback, repeat initialization, source-backed counts, authentication and origin enforcement. A CLI seed remains available as an alternative for operators with authenticated Cloudflare access; do not run both paths as competing synchronization systems.


## Runtime prerequisite: static-only deployments

Cloudflare cannot attach D1 bindings or runtime variables to a Worker version that only contains static assets. The repository now includes a root `wrangler.jsonc` with `main: exponential-index/server/worker.mjs`, the existing asset directory and selective API routing. Root `package.json` / `package-lock.json` install the server dependencies during Workers Builds. Use the repository root as the build root and `npx wrangler deploy` (or `npm run deploy`) as the deploy command. No frontend compilation is needed. Do not deploy with a separate config that omits `main`.

Deploy this runtime before attempting to add a binding in the dashboard. Confirm `/exponential-index/api/status` returns JSON with `configured: false`, public pages remain available, and the admin session endpoint returns 503 until configuration is complete. Then create the research D1 database and register its actual ID in the root configuration as binding `DB`. Do not add a placeholder binding: the initial runtime deliberately has no D1 declaration and creates no database automatically.

The root configuration is the production deployment source of truth. Its `keep_vars: true` preserves runtime variables entered in the dashboard, but does not preserve undeclared resource bindings. After creating D1, add its actual binding to the root configuration before subsequent deployments. Set the administrator email and Access settings through runtime variables or the ignored local configuration; do not put credentials in Git. Use `server/wrangler.example.jsonc` only as a reference for the required D1/Access fields, not as a second competing production config. Local administrator settings were prepared separately and are not active on Cloudflare yet.


## What runs now

The public observatory is `exponential-index.html`. It uses a small static JSON snapshot and standard browser SVG; no paid chart library, external AI model, tracking script, API key or public database credential is required. Existing courses and fieldnotes keep their current architecture.

The initial release has six validated annual series, 196 historical observations, 45 registered scenario predictions, 21 category sections (the requested twenty plus connectivity context), and a catalog of 38 potential sources. Four source methods are implemented: Epoch CSV, World Bank JSON, reviewed IC3 imports, and Crossref bibliographic discovery. A seventh registered metric, research spending, is quarantined because the API returned values outside its percentage bounds. It is not charted. Most catalog entries remain **onboarding**, not working integrations. This is a staged research platform, not comprehensive measurement of technological progress.

No human-reviewed monthly report has been published. Monthly drafts contain explicit gaps and cannot automatically become approved reports. The first milestone is a source-confirmed IEA report release; it is not labeled a technological breakthrough. Convergence links are qualitative dependencies or explicitly hypothetical feedback, without invented numeric strengths.

## Local use and checks

From the repository root, with Python 3.12+ and Node 24:

```powershell
python exponential-index/pipeline.py --mode daily
python -m unittest discover -s exponential-index/tests -v
node --check exponential-index/app.js
node --test tests/course-state.test.js
python -m http.server 8765 --bind 127.0.0.1
```

Open `http://127.0.0.1:8765/exponential-index.html`. To run optional browser checks, install Playwright in a separate environment and set `PLAYWRIGHT_MODULE` to that package path; `node exponential-index/tests/browser.cjs` uses installed Microsoft Edge. Screenshots go to the OS temporary directory.

For the optional API, run `npm ci --ignore-scripts`, `npm test` and `npm audit --audit-level=high` inside `exponential-index/server`. `package-lock.json` pins the dependency tree. The Python pipeline has no third-party dependencies. The `Research validation` GitHub workflow runs the scientific, API and dependency checks on relevant pull requests and manual dispatch. Keep these workflows current through normal reviewed dependency updates.

## Scheduling and monitoring

`.github/workflows/exponential-index.yml` checks sources daily at 10:43 UTC, subject to GitHub scheduling delays and repository Actions settings. It recalculates eligible models on Mondays, creates an immutable descriptive weekly summary, and generates an unpublished monthly draft on the first day of the month. A dataset revision is modeled immediately. Annual indicators remain annual even when checked daily.

The workflow commits only the public read model, archive versions, analysis cache, prediction/model registry and weekly summaries. Cloudflare's existing Git build publishes the updated static files. It uploads a database backup and unapproved report drafts as workflow artifacts with 30-day retention. **Artifacts inherit repository access: a public repository is not a private editorial workspace.** Drafts are labeled drafts and are not linked as approved reports. Use a private artifact store/repository if confidentiality is needed.

Each network response has a 15 MB ceiling, HTTPS and registered-host checks, a timeout, cache validators, conservative pacing, and bounded retries with exponential backoff. Redirects cannot leave registered retrieval hosts. API schema failures, duplicate periods, invalid units, future observation years, nonfinite numbers and physical-bound violations fail validation. Crossref discovery is restricted to the previous fourteen days through today; future-dated or malformed records are omitted. No article full text or abstracts are republished. No external text is executed or passed to an autonomous agent.

`data/public.json` contains jobs and data-quality issues. The dashboard displays source status and the actual last observation year, retrieval timestamp and verification timestamp. A failed source preserves its last good version and is marked stale; total loss of valid/preserved data aborts replacement. The workflow commits a valid partial snapshot, then fails its health step if an ingestion issue remains, making the failure visible in Actions. The initial research-spending issue will keep that health step red until resolved or the registration is deliberately disabled. Do not loosen the percentage bounds to hide it.

Weekly change prompts use a declared 25% consecutive-observation threshold. These are descriptive flags, not statistical significance tests or causal conclusions. Model split-fit change points are also labeled heuristic. Inspect the source and methodology before interpreting a jump. Restore an earlier public snapshot with a reviewed Git revert; do not delete historical dataset/prediction files.

## Source onboarding and manual imports

`config.json` is the source and metric registry. For **each** new provider, record the supported endpoint, official documentation, license/attribution, observed rate policy, cadence, geography, units, limitations and verification date before adding a retrieval adapter. A list of official source websites does not constitute that review. Do not automate onboarding-only entries, guess unpublished APIs, use credentials from a browser session, bypass paywalls or copy protected article text.

Initial reviewed access references:

- Epoch: [data](https://epoch.ai/data), [model dataset](https://epoch.ai/data/ai-models), [documentation](https://epoch.ai/data/ai-models-documentation). Retain attribution and underlying references. Annual maxima are drawn from a curated, incomplete database; estimates and selection bias matter. No benchmark capability claim is made.
- World Bank: [Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation), [reuse terms](https://data.worldbank.org/summary-terms-of-use). Default CC BY 4.0 is subject to indicator-specific exceptions; preserve the original provider in metadata. API update date is not an observation's publication date. Missing publication dates remain null.
- Crossref: [REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/), [metadata licenses](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information/). Retrieve small metadata batches, respect response limits, and store titles, DOIs, links and dates only. Discovery does not establish peer review or scientific validity.
- FBI IC3: [2023 official release](https://www.ic3.gov/PSA/2024/PSA240318), [2024 report](https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf), [2024 release date](https://www.fbi.gov/contact-us/field-offices/atlanta/news/the-fbi-released-its-internet-crime-report-2024). The initial two nominal rounded totals are $12.5 billion for 2023 and $16.6 billion for 2024, not complete estimates of cybercrime. They are excluded from progress scoring. Import later years only after source review.
- Convergence context: [IEA Energy and AI](https://www.iea.org/reports/energy-and-ai), published 10 April 2025, CC BY 4.0. Its infrastructure discussion supports qualitative dependencies, not fitted causal coefficients.

The initial source checks occurred on 28 December 2026; runtime timestamps record subsequent checks. Source-specific notes and retrieval policies are in `config.json`. Sources without supported automation use a reviewed JSON import rather than an invented adapter.

Use `manual/ic3-losses.json` as the import format. Required fields: `metric_id`, exact `unit`, `verification_status: manually_verified`, `review_note`, `license`, optional `publication_date`, and `observations` with integer `year`, finite `value`, HTTPS `source_url`, and publication date or null. Add a new metric to `config.json` with `adapter: manual`, `file: manual/your-file.json`, declared bounds and methodology, then run the pipeline and review the diff. Never fill missing years by interpolation or invent a verification claim. A changed unit or methodology needs a new metric ID. Source revisions produce a new immutable version with a `supersedes` link. Keep originals.

New providers may require keys or subscriptions. Stop at configuration when a provider requires an unavailable credential or paid entitlement; do not buy or activate it automatically. Credentials belong in server-side secrets or Actions secrets, never the public registry.

## Models and reproducibility

`models.py` compares a persistence baseline with linear, log-linear exponential, fixed-ceiling logistic and fixed-ceiling Gompertz fits. It selects the lowest expanding-window holdout MAE in original units. Fits use a recent window capped at twenty observations. At least eight observations spanning seven years are required; projection ends at twice the training span. Compare candidates, sample sizes, held-out errors and validation horizons before interpreting 2030/2035/2050 outputs. Current models are descriptive and their short holdouts do not validate long-horizon outcomes.

Conditional pointwise 95% prediction intervals are available only for linear fits with at least twelve observations and residual lag correlation at most 0.4 in magnitude. They assume independent approximately normal constant-variance residuals. Model selection, causality, structural breaks and unmeasured constraints are outside the interval. Truncating an interval at physical bounds changes nominal coverage. Do not relabel subjective scenarios as confidence intervals.

Scenarios multiply change from the last observation by 0.6, 1 and 1.4. The dashboard constraint control further attenuates that change. Energy, capital, chips, regulation, physical limits, saturation, engineering and economic disruption are explicit but **unmeasured** constraints; no fitted causal constraint model is claimed. The original baseline registry remains unchanged by a visitor's sensitivity controls.

Model definitions live in `models.py`, analysis results in `data/analysis.json`, full model records in `data/models.json`, and original scenario predictions in `data/predictions.json`. Change `MODEL_VERSION` whenever model rules change; do not edit published predictions. New forecasts reference earlier predictions through `revises`. When the target year has ended and a source supplies the outcome, a separate evaluation records the actual dataset version and absolute error. Historical backtests are never counted as prospective successes.

The experimental index is a **level index**, not a validated acceleration rate. Each eligible metric equals 100 in 2015; positive metric ratios are geometrically averaged within groups, then across available progress groups. It uses a balanced common-year panel and renormalizes weights over observed groups. It excludes risk and shows missing groups, metric contributions and weight sensitivity. It can be dominated by selected proxies and correlated compute inputs. Do not interpret its level as a percentage increase in human intelligence, welfare or overall progress.

## Editorial approval and individual report pages

Monthly drafts have thirteen sections. Empty research sections explicitly say no editorially verified findings are available. The content hash binds the period, sections and source snapshot. A report must be reviewed and improved before approval; no generated draft is automatically described as verified.

To approve a reviewed local draft:

```powershell
python exponential-index/reports.py exponential-index/review-drafts/monthly-YYYY-MM.json --reviewer "Your name" --note "Sources, claims and limitations checked; describe review" --expected-hash "EXACT_REVIEWED_CONTENT_HASH"
python exponential-index/pipeline.py --mode daily --skip-publications
```

Editing a draft changes its hash; recompute it with `pipeline.digest` over `period`, `sections`, `snapshot_id` and review that exact content. Do not simply copy a prior approval hash. Approval creates an immutable `reports/monthly-YYYY-MM-rN.html` and JSON file, an approved archive record, and an editorial audit entry. New revisions use a new ID. Commit the new files through normal repository review. Individual report pages support browser Print / Save as PDF; metric CSV and chart SVG exports remain available on the dashboard.

Alternatively, the **Approve a reviewed Exponential Index report** workflow lets a repository collaborator supply the source research workflow run ID, month, exact reviewed content hash and review note. It downloads the labeled draft artifact, verifies the content hash, records the authenticated GitHub actor as reviewer, and creates the same versioned files. Only explicitly dispatched approvals publish. Require branch protection and a deployment/review environment if additional separation of duties is needed; these account policies are not configured by this code. The initial archive stays empty until an actual person reviews a report.

## Checking Cloudflare before activating the optional admin API

No D1 database or Access application has been confirmed for this account, and none was created or charged during implementation. The public platform works without either. Cloudflare KV, R2 and Scheduled Workers are not needed for the initial architecture: Git stores public snapshots, Actions runs scheduled jobs, and local SQLite plus artifact backups stores the normalized workbench. This avoids a second scheduler and an object-store dependency. Reassess provider quotas and retention when usage grows; do not assume free-tier capacity or enable billing upgrades automatically.

In the Cloudflare dashboard:

1. Under **Workers & Pages**, open `0daynova`, then inspect its settings and bindings. Record any existing D1 binding name and database ID. Under **Storage & Databases / D1**, check whether a suitable research database already exists.
2. In **Zero Trust / Access controls / Applications**, check for an application protecting this website's admin/API paths. Record its team domain and application audience. Do not send passwords or account API tokens in chat.
3. If they are absent, create a dedicated D1 database and an Access application only after reviewing your account's current plan and limits. Choose your own administrator email allowlist, require a secure identity provider and MFA, and protect both `/exponential-index/admin.html` and `/exponential-index/api/admin/*` on the **actual** hostname. An Access login screen alone does not replace the API's JWT validation.
4. Copy `server/wrangler.example.jsonc` to ignored `server/wrangler.jsonc`. Fill in the database ID, Access team domain, audience, admin email allowlist and exact allowed origin. The example serves the existing repository assets with API routing. It would replace the existing `0daynova` deployment when deployed: test with a separate preview worker/hostname first and preserve the current deploy configuration. Do not point an independent second Worker at a `workers.dev` route that belongs to another Worker. A separate service can instead be integrated using a service binding in a reviewed router.
5. Apply `schema.sql` to the selected D1 database using Wrangler's documented D1 execution command. For an initial seed, run `python exponential-index/export_db.py exponential-index/.cache/d1-seed.sql`, inspect it, then apply that file. Seed an empty schema only; this is not a live reconciliation or conflict-resolution tool. Keep an export of existing D1 data first if reusing a database.
6. Deploy the API only after preview tests pass. `server/worker.mjs` uses the established `jose` library to verify the Access signature, fixed issuer, audience, expiration and administrator identity. It refuses missing configuration, missing/invalid sessions, non-JSON writes, cross-origin writes, large bodies, duplicate periods, changed import units and invalid bounds. SQL writes use bound parameters and atomic batches; every import/source/metric/report action records an audit entry. The admin interface never uses localStorage authentication.
7. Test with no session, a non-admin account, an expired session and an allowed admin. Confirm that the public dashboard still serves and the admin API is protected on every exposed hostname, including previews. The status route exposes configuration state only. Its existence does not prove end-to-end Access/D1 deployment.

The optional API supports source staging, new metric definitions, versioned manual corrections, review records, ingestion/error/prediction/audit inspection and report decisions. It is a research workbench. **D1 changes do not silently update the public static snapshot.** Export and review source/metric/import/report changes into the repository, run the pipeline, and publish through the immutable release workflow. Model parameters and methodology are code/config changes reviewed in Git, not arbitrary server-executed code from an admin textarea. Automated D1-to-Git reconciliation and a live public D1 read model are intentionally not claimed as implemented.

Official setup references: [Access token validation](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/), [Workers static assets](https://developers.cloudflare.com/workers/static-assets/), [Wrangler configuration](https://developers.cloudflare.com/workers/wrangler/configuration/), [D1 documentation](https://developers.cloudflare.com/d1/). Verify account settings and current limits before changing deployments.

## Backups and recovery

The pipeline writes a consistent SQLite backup to `.cache/backup.sqlite` after each successful snapshot. Actions retains it as a 30-day artifact. Immutable JSON dataset/model/prediction archives in Git can rebuild normalized tables on a clean machine; tests exercise clean restoration. Approved report pages and editorial audit records remain versioned. Export D1 regularly with its documented backup/export tools after activation; store access-controlled copies separately and test restoration before relying on it. The optional D1 backend is not covered by the static pipeline backup until you deliberately export it.

`review-drafts`, caches, dependencies, server configuration, local secrets, `.git`, `.aws` and tool directories are excluded from public static assets by `.assetsignore`. Confirm this with the actual hosting/build configuration during deployment. API errors do not echo tokens or SQL details. The service does not fetch arbitrary admin-supplied URLs. Avoid logging private sessions and retain audit data under your chosen policy.

## Remaining research work

Broaden verified coverage through individually reviewed source integrations; validate a real capability benchmark before populating Intelligence; add independently reviewed milestones; improve long-horizon validation and interval calibration; replace coarse subjective constraints only when measured input series support them; evaluate whether the composite can validly measure acceleration rather than selected level changes. Current gaps are visible, not simulated away. No active exploitation or cryptanalytic research is part of this observatory.
