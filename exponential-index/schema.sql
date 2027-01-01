PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL, access_method TEXT NOT NULL, license TEXT, cadence TEXT, metadata_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS categories (id TEXT PRIMARY KEY, name TEXT NOT NULL, sort_order INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS metrics (id TEXT PRIMARY KEY, category_id TEXT NOT NULL REFERENCES categories(id), source_id TEXT NOT NULL REFERENCES sources(id), name TEXT NOT NULL, unit TEXT NOT NULL, methodology TEXT NOT NULL, metadata_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dataset_versions (id TEXT PRIMARY KEY, metric_id TEXT NOT NULL REFERENCES metrics(id), retrieved_at TEXT NOT NULL, publication_date TEXT, content_hash TEXT NOT NULL, supersedes TEXT REFERENCES dataset_versions(id), metadata_json TEXT NOT NULL, UNIQUE(metric_id,content_hash));
CREATE TABLE IF NOT EXISTS observations (id INTEGER PRIMARY KEY, version_id TEXT NOT NULL REFERENCES dataset_versions(id), period TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL, source_url TEXT NOT NULL, retrieved_at TEXT NOT NULL, publication_date TEXT, methodology TEXT NOT NULL, verification_status TEXT NOT NULL CHECK(verification_status IN ('source_validated','manually_verified','pending')), detail_json TEXT NOT NULL, UNIQUE(version_id,period));
CREATE TABLE IF NOT EXISTS research_publications (id TEXT PRIMARY KEY, title TEXT NOT NULL, category_id TEXT REFERENCES categories(id), url TEXT NOT NULL, publication_date TEXT, retrieved_at TEXT NOT NULL, verification_status TEXT NOT NULL DEFAULT 'discovered', metadata_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS forecast_models (id TEXT PRIMARY KEY, metric_id TEXT NOT NULL REFERENCES metrics(id), version_id TEXT NOT NULL REFERENCES dataset_versions(id), created_at TEXT NOT NULL, model_name TEXT NOT NULL, sample_size INTEGER NOT NULL, validation_json TEXT NOT NULL, assumptions_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS predictions (id TEXT PRIMARY KEY, metric_id TEXT NOT NULL REFERENCES metrics(id), model_id TEXT REFERENCES forecast_models(id), created_at TEXT NOT NULL, target_date TEXT NOT NULL, scenario TEXT NOT NULL, value REAL NOT NULL, lower_bound REAL, upper_bound REAL, confidence_level REAL, revises TEXT REFERENCES predictions(id), assumptions_json TEXT NOT NULL, evidence_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS prediction_evaluations (id INTEGER PRIMARY KEY, prediction_id TEXT NOT NULL REFERENCES predictions(id), evaluated_at TEXT NOT NULL, actual_value REAL NOT NULL, actual_version_id TEXT NOT NULL REFERENCES dataset_versions(id), absolute_error REAL NOT NULL, UNIQUE(prediction_id,actual_version_id));
CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, period TEXT NOT NULL, title TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('draft','approved','rejected')), created_at TEXT NOT NULL, body_json TEXT NOT NULL, reviewed_by TEXT, reviewed_at TEXT, review_note TEXT, revision INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS relationships (id TEXT PRIMARY KEY, from_category TEXT NOT NULL REFERENCES categories(id), to_category TEXT NOT NULL REFERENCES categories(id), kind TEXT NOT NULL, evidence_json TEXT NOT NULL, constraints_json TEXT NOT NULL, confidence TEXT NOT NULL, strength REAL);
CREATE TABLE IF NOT EXISTS breakthrough_events (id TEXT PRIMARY KEY, category_id TEXT NOT NULL REFERENCES categories(id), event_date TEXT NOT NULL, title TEXT NOT NULL, source_url TEXT NOT NULL, verification_status TEXT NOT NULL, metadata_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS data_quality_issues (id INTEGER PRIMARY KEY, metric_id TEXT, source_id TEXT, created_at TEXT NOT NULL, severity TEXT NOT NULL, message TEXT NOT NULL, resolved_at TEXT);
CREATE TABLE IF NOT EXISTS ingestion_jobs (id TEXT PRIMARY KEY, source_id TEXT, started_at TEXT NOT NULL, finished_at TEXT, status TEXT NOT NULL, detail_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, occurred_at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, entity_id TEXT NOT NULL, before_json TEXT, after_json TEXT);
CREATE TABLE IF NOT EXISTS rate_limits (bucket TEXT PRIMARY KEY, window_start INTEGER NOT NULL, count INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS public_snapshots (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS observations_version_period ON observations(version_id,period);
CREATE INDEX IF NOT EXISTS predictions_metric_date ON predictions(metric_id,target_date);
CREATE INDEX IF NOT EXISTS reports_status ON reports(status,period);
CREATE TRIGGER IF NOT EXISTS immutable_predictions BEFORE UPDATE ON predictions BEGIN SELECT RAISE(ABORT,'Predictions are immutable; publish a revision'); END;
CREATE TRIGGER IF NOT EXISTS immutable_observations BEFORE UPDATE ON observations BEGIN SELECT RAISE(ABORT,'Observations are immutable; create a dataset version'); END;

CREATE TRIGGER IF NOT EXISTS retain_predictions BEFORE DELETE ON predictions BEGIN SELECT RAISE(ABORT,'Predictions cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS retain_observations BEFORE DELETE ON observations BEGIN SELECT RAISE(ABORT,'Observations cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS immutable_versions BEFORE UPDATE ON dataset_versions BEGIN SELECT RAISE(ABORT,'Dataset versions are immutable'); END;

CREATE TABLE IF NOT EXISTS application_migrations (id TEXT PRIMARY KEY, applied_at TEXT NOT NULL, actor TEXT NOT NULL, snapshot_id TEXT NOT NULL);
