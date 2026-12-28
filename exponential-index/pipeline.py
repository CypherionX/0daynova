"""Validated public data pipeline. No LLM, scraping, or arbitrary-URL execution."""
import argparse
import csv
import hashlib
import html
import io
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date, datetime, timedelta, timezone

from models import analyze, composite, MODEL_VERSION

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
CACHE = ROOT / ".cache"
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
ALLOWED_HOSTS = {"epoch.ai", "www.epoch.ai", "api.worldbank.org", "api.crossref.org"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(encoded, encoding="utf-8")
    temp.replace(path)


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def safe_url(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.username or parsed.password or not parsed.hostname:
        raise ValueError("Only credential-free HTTPS source URLs are permitted")
    return url


class SourceRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        safe_url(newurl)
        if urllib.parse.urlsplit(newurl).hostname not in ALLOWED_HOSTS:
            raise ValueError("Redirect outside registered retrieval hosts")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Fetcher:
    def __init__(self, cache=CACHE, retries=3):
        self.cache, self.retries, self.last = Path(cache), retries, 0
        self.cache.mkdir(parents=True, exist_ok=True)
        self.opener = urllib.request.build_opener(SourceRedirects())

    def get(self, url, ttl=20 * 3600):
        safe_url(url)
        if urllib.parse.urlsplit(url).hostname not in ALLOWED_HOSTS:
            raise ValueError("Unregistered retrieval host")
        key = hashlib.sha256(url.encode()).hexdigest()
        body_path, meta_path = self.cache / (key + ".body"), self.cache / (key + ".json")
        metadata = read_json(meta_path, {})
        if body_path.exists() and time.time() - metadata.get("checked_epoch", 0) < ttl:
            return body_path.read_bytes(), dict(metadata, cache="fresh")
        headers = {"User-Agent": "0DayNova-ExponentialIndex/1.0 (+https://github.com/CypherionX/0daynova)", "Accept": "application/json,text/csv;q=0.9"}
        if metadata.get("etag"):
            headers["If-None-Match"] = metadata["etag"]
        if metadata.get("last_modified"):
            headers["If-Modified-Since"] = metadata["last_modified"]
        for attempt in range(self.retries):
            time.sleep(max(0, 1 - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            try:
                with self.opener.open(urllib.request.Request(url, headers=headers), timeout=25) as response:
                    if urllib.parse.urlsplit(response.url).hostname not in ALLOWED_HOSTS:
                        raise ValueError("Response outside allowed hosts")
                    body = response.read(15_000_001)
                    if len(body) > 15_000_000:
                        raise ValueError("Source response exceeds 15 MB limit")
                    metadata = {"url": url, "retrieved_at": now(), "checked_at": now(), "checked_epoch": time.time(),
                                "etag": response.headers.get("ETag"), "last_modified": response.headers.get("Last-Modified"),
                                "sha256": hashlib.sha256(body).hexdigest(), "rate_limit": response.headers.get("X-Rate-Limit-Limit"),
                                "rate_interval": response.headers.get("X-Rate-Limit-Interval")}
                    body_path.write_bytes(body)
                    write_json(meta_path, metadata)
                    return body, dict(metadata, cache="network")
            except urllib.error.HTTPError as exc:
                if exc.code == 304 and body_path.exists():
                    metadata.update(checked_at=now(), checked_epoch=time.time())
                    write_json(meta_path, metadata)
                    return body_path.read_bytes(), dict(metadata, cache="revalidated")
                if exc.code not in (429, 500, 502, 503, 504) or attempt + 1 == self.retries:
                    raise
                delay = exc.headers.get("Retry-After", "")
                time.sleep(min(15, int(delay)) if delay.isdigit() else 2 ** attempt)
            except (urllib.error.URLError, TimeoutError):
                if attempt + 1 == self.retries:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("Source retrieval failed")


def validate_points(metric, observations):
    if not isinstance(observations, list) or not observations or len(observations) > 5000:
        raise ValueError("Expected 1..5000 observations")
    years, normalized = set(), []
    lo, hi = metric["bounds"]
    for point in observations:
        year, value = point.get("year"), point.get("value")
        if not isinstance(year, int) or isinstance(year, bool) or not 1900 <= year <= date.today().year:
            raise ValueError("Invalid or future observation year")
        if year in years:
            raise ValueError("Duplicate observation period")
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
            raise ValueError("Observation must be a finite number")
        if (lo is not None and value < lo) or (hi is not None and value > hi):
            raise ValueError("Observation outside declared bounds")
        safe_url(point["source_url"])
        publication = point.get("publication_date")
        if publication:
            date.fromisoformat(publication[:10])
        normalized.append(dict(point, year=year, value=float(value), publication_date=publication or None))
        years.add(year)
    return sorted(normalized, key=lambda p: p["year"])


def manual_import(metric, path):
    content = read_json(path)
    if content.get("metric_id") != metric["id"] or content.get("unit") != metric["unit"]:
        raise ValueError("Manual import metric or unit mismatch")
    if content.get("verification_status") != "manually_verified" or not content.get("review_note") or not content.get("license"):
        raise ValueError("Manual imports require a source review note, license, and explicit verification status")
    return validate_points(metric, content["observations"]), {"retrieved_at": now(), "checked_at": now(), "sha256": digest(content), "review_note": content["review_note"], "publication_date": content.get("publication_date"), "verification_status": "manually_verified"}


def epoch_points(metric, body):
    rows = csv.DictReader(io.StringIO(body.decode("utf-8-sig")))
    required = {"Model", "Publication date", metric["field"]}
    if not required.issubset(rows.fieldnames or []):
        raise ValueError("Epoch schema changed: missing required fields")
    annual = {}
    for row in rows:
        raw_date = row["Publication date"].strip()
        try:
            published = date.fromisoformat(raw_date)
            value = float(row[metric["field"]])
        except (ValueError, TypeError):
            continue
        if published > date.today() or not 1950 <= published.year <= date.today().year or not math.isfinite(value) or value <= 0:
            continue
        year = published.year
        if year not in annual or value > annual[year]["value"]:
            annual[year] = {"year": year, "value": value, "publication_date": raw_date,
                            "source_url": "https://epoch.ai/data/ai-models", "source_detail": row["Model"][:180], "estimated": True}
    return validate_points(metric, list(annual.values()))


def worldbank_points(metric, body):
    response = json.loads(body)
    if not isinstance(response, list) or len(response) != 2 or not isinstance(response[1], list):
        raise ValueError("World Bank schema changed")
    if response[0].get("pages") != 1:
        raise ValueError("Unexpected pagination; refusing incomplete series")
    points = []
    for row in response[1]:
        if row.get("indicator", {}).get("id") != metric["indicator"] or row.get("countryiso3code") != "WLD":
            raise ValueError("Unexpected indicator or geography")
        if row["value"] is not None:
            points.append({"year": int(row["date"]), "value": row["value"], "source_url": f'https://data.worldbank.org/indicator/{metric["indicator"]}?locations=1W', "publication_date": None})
    return validate_points(metric, points), response[0].get("lastupdated")


def initialize(db):
    db.executescript((ROOT / "schema.sql").read_text())
    for i, category in enumerate(CONFIG["categories"]):
        db.execute("INSERT INTO categories VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name", (category["id"], category["name"], i))
    for source in CONFIG["sources"]:
        db.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET metadata_json=excluded.metadata_json", (source["id"], source["name"], source["url"], source["method"], source["license"], source["cadence"], json.dumps(source)))
    for metric in CONFIG["metrics"]:
        existing = db.execute("SELECT unit,methodology FROM metrics WHERE id=?", (metric["id"],)).fetchone()
        if existing and existing != (metric["unit"], metric["methodology"]):
            raise ValueError("Changed units or methodology require a new metric ID: " + metric["id"])
        db.execute("INSERT INTO metrics VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET metadata_json=excluded.metadata_json", (metric["id"], metric["category"], metric["source"], metric["name"], metric["unit"], metric["methodology"], json.dumps(metric)))
    versions = [read_json(path) for path in (DATA / "versions").glob("*/*.json")]
    for version in sorted(versions, key=lambda v: v["retrieved_at"]):
        add_version(db, version, archive=False)
    # Restore the immutable registry on clean CI machines before adding revisions.
    saved_models = read_json(DATA / "models.json", {})
    for model in saved_models.values():
        db.execute("INSERT INTO forecast_models VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (model["id"], model["metric_id"], model["version_id"], model["created_at"], model["name"], model["sample_size"], json.dumps(model["validation"]), json.dumps(model["assumptions"])))
    for p in read_json(DATA / "predictions.json", []):
        db.execute("INSERT INTO forecast_models VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (p["model_id"], p["metric_id"], p["version_id"], p["created_at"], p["model"], 0, "[]", json.dumps(p["assumptions"])))
        interval = p.get("range") or {}
        db.execute("INSERT INTO predictions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (p["id"], p["metric_id"], p["model_id"], p["created_at"], p["target_date"], p["scenario"], p["value"], interval.get("lower"), interval.get("upper"), p.get("confidence_level"), p.get("revises"), json.dumps(p["assumptions"]), json.dumps(p["evidence"])))
    for r in read_json(ROOT / "relationships.json", []):
        db.execute("INSERT INTO relationships VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET evidence_json=excluded.evidence_json", (r["id"], r["from"], r["to"], r["kind"], json.dumps(r), json.dumps(r["constraints"]), r["confidence"], r.get("strength")))
    for event in read_json(ROOT / "timeline.json", []):
        db.execute("INSERT INTO breakthrough_events VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (event["id"], event["category"], event["date"], event["title"], event["source"], event["status"], json.dumps(event)))
    for report in read_json(DATA / "approved-reports.json", []):
        db.execute("INSERT INTO reports VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (report["id"], report["period"], report["title"], "approved", report["created_at"], json.dumps(report), report["reviewed_by"], report["reviewed_at"], report["review_note"], report["revision"]))
    db.commit()


def add_version(db, version, archive=True):
    metric_id, version_id = version["metric_id"], version["id"]
    if db.execute("SELECT 1 FROM dataset_versions WHERE id=?", (version_id,)).fetchone():
        return False
    db.execute("INSERT INTO dataset_versions VALUES (?,?,?,?,?,?,?)", (version_id, metric_id, version["retrieved_at"], version.get("publication_date"), version["content_hash"], version.get("supersedes"), json.dumps(version["metadata"])))
    metric = next(m for m in CONFIG["metrics"] if m["id"] == metric_id)
    for point in validate_points(metric, version["observations"]):
        db.execute("INSERT INTO observations(version_id,period,value,unit,source_url,retrieved_at,publication_date,methodology,verification_status,detail_json) VALUES (?,?,?,?,?,?,?,?,?,?)", (version_id, str(point["year"]), point["value"], metric["unit"], point["source_url"], version["retrieved_at"], point.get("publication_date"), metric["methodology"], version["metadata"].get("verification_status", "source_validated"), json.dumps(point)))
    if archive:
        write_json(DATA / "versions" / metric_id / (version_id + ".json"), version)
    return True


def discover(fetcher):
    since = (date.today() - timedelta(days=14)).isoformat()
    query = urllib.parse.urlencode({"query.title": "artificial intelligence", "filter": "from-pub-date:" + since + ",until-pub-date:" + date.today().isoformat() + ",type:journal-article", "rows": 12, "sort": "published", "order": "desc", "select": "DOI,title,URL,published"})
    body, metadata = fetcher.get("https://api.crossref.org/works?" + query)
    response = json.loads(body)
    records = []
    for item in response["message"]["items"]:
        doi = item.get("DOI", "")
        if not doi or len(doi) > 250 or not isinstance(item.get("title"), list):
            continue
        parts = item.get("published", {}).get("date-parts", [[]])[0]
        try:
            effective = date(*(parts + [1] * (3 - len(parts))))
            if not date.fromisoformat(since) <= effective <= date.today():
                continue
        except (TypeError, ValueError):
            continue
        published = "-".join(str(n).zfill(2) if i else str(n) for i, n in enumerate(parts))
        records.append({"id": doi, "title": str(item["title"][0])[:300], "url": "https://doi.org/" + urllib.parse.quote(doi, safe="/"), "publication_date": published or None, "category": "ai-capabilities", "retrieved_at": metadata["retrieved_at"], "verification_status": "discovered", "note": "Bibliographic discovery only; results and peer-review status have not been independently assessed."})
    return records, metadata


def make_report(bundle, period):
    sections = ["Executive summary", "Major technological developments", "AI capability changes", "Mathematical and scientific breakthroughs", "Computing and infrastructure", "Cybersecurity and societal risks", "Robotics and automation", "Cross-technology relationships", "Updated forecasts", "Prediction accuracy", "Emerging opportunities", "Research limitations", "Sources and references"]
    body = []
    for title in sections:
        text = "No editorially verified findings are available for this section in the initial coverage."
        if title == "Executive summary":
            text = f'This draft summarizes {len(bundle["metrics"])} source-backed series in a snapshot retrieved {bundle["generated_at"]}. It is not a claim that all observations occurred in {period}.'
        elif title == "Computing and infrastructure":
            text = "; ".join(f'{m["name"]}: latest observation {m["observations"][-1]["year"]}, {m["observations"][-1]["value"]:g} {m["unit"]}' for m in bundle["metrics"] if m["category"] in ("ai-compute", "energy", "connectivity"))
        elif title == "Updated forecasts":
            text = "Forecasts are mechanical trend projections with rolling-origin validation. Long horizons and subjective constraints require interpretation; consult the metric-specific diagnostics."
        elif title == "Prediction accuracy":
            evaluated = [p for p in bundle["predictions"] if p.get("evaluations")]
            text = f'{len(evaluated)} registered predictions have an observed target outcome. Historical model holdouts are reported separately and are not prospective prediction successes.'
        elif title == "Research limitations":
            text = "Coverage is incomplete; annual releases lag; estimated compute is not intelligence; aggregate trends do not establish causation. Source validation is not independent replication. This draft requires editorial approval."
        elif title == "Sources and references":
            text = "\n".join(s["name"] + ": " + s["url"] for s in bundle["sources"] if s["status"] in ("tested", "manual_verified"))
        body.append({"title": title, "text": text})
    return {"id": "monthly-" + period, "period": period, "title": "Monthly AI Acceleration Report — " + period, "status": "draft", "created_at": now(), "snapshot_id": bundle["snapshot_id"], "sections": body}


def run(mode="auto", discover_publications=True):
    DATA.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(CACHE / "research.sqlite")
    initialize(db)
    previous = read_json(DATA / "public.json", {})
    fetcher = Fetcher()
    epoch_cache = None
    output, jobs, issues = [], [], []
    analyses = read_json(DATA / "analysis.json", {})
    current_versions = {}
    for path in (DATA / "versions").glob("*/*.json"):
        version = read_json(path)
        prior = current_versions.get(version["metric_id"])
        if not prior or version["retrieved_at"] > prior["retrieved_at"]:
            current_versions[version["metric_id"]] = version
    for metric in CONFIG["metrics"]:
        started, job_id = now(), str(uuid.uuid4())
        try:
            if metric["adapter"] == "epoch":
                if epoch_cache is None:
                    epoch_cache = fetcher.get("https://epoch.ai/data/notable_ai_models.csv")
                body, metadata = epoch_cache
                points = epoch_points(metric, body)
            elif metric["adapter"] == "worldbank":
                url = f'https://api.worldbank.org/v2/country/WLD/indicator/{metric["indicator"]}?format=json&per_page=1000'
                body, metadata = fetcher.get(url)
                points, updated = worldbank_points(metric, body)
                metadata = dict(metadata, source_updated_at=updated)
                # Retain original-provider attribution, not just the API intermediary.
                info, _ = fetcher.get(f'https://api.worldbank.org/v2/indicator/{metric["indicator"]}?format=json')
                descriptor = json.loads(info)[1][0]
                metadata["original_provider"] = descriptor.get("sourceOrganization", "")[:1000]
                metadata["source_definition"] = descriptor.get("sourceNote", "")[:1200]
            else:
                points, metadata = manual_import(metric, ROOT / metric["file"])
            metadata.setdefault("verification_status", "source_validated")
            content_hash = digest({"points": points, "source_hash": metadata["sha256"]})
            prior = current_versions.get(metric["id"])
            if prior and prior["content_hash"] == content_hash:
                version = prior
            else:
                version = {"id": metric["id"] + "-" + content_hash[:16], "metric_id": metric["id"], "retrieved_at": metadata["retrieved_at"], "publication_date": metadata.get("publication_date"), "content_hash": content_hash, "supersedes": prior["id"] if prior else None, "metadata": metadata, "observations": points}
                add_version(db, version)
                current_versions[metric["id"]] = version
                db.execute("INSERT INTO audit_logs(occurred_at,actor,action,entity_id,after_json) VALUES (?,?,?,?,?)", (now(), "pipeline", "dataset_version_created", version["id"], json.dumps({"hash": content_hash})))
            entry = dict(metric, observations=version["observations"], version_id=version["id"], retrieved_at=version["retrieved_at"], last_verified_at=metadata["checked_at"], publication_date=version.get("publication_date"), source_metadata=version["metadata"], stale=False)
            job = {"id": job_id, "metric": metric["id"], "source": metric["source"], "status": "ok", "started_at": started, "finished_at": now(), "records": len(points), "cache": metadata.get("cache", "manual")}
        except Exception as exc:
            prior = current_versions.get(metric["id"])
            issue = {"metric": metric["id"], "source": metric["source"], "severity": "error", "message": str(exc)[:400], "created_at": now()}
            issues.append(issue)
            db.execute("INSERT INTO data_quality_issues(metric_id,source_id,created_at,severity,message) VALUES (?,?,?,?,?)", (metric["id"], metric["source"], issue["created_at"], "error", issue["message"]))
            job = {"id": job_id, "metric": metric["id"], "source": metric["source"], "status": "error", "started_at": started, "finished_at": now(), "error": issue["message"]}
            if not prior:
                jobs.append(job)
                db.execute("INSERT INTO ingestion_jobs VALUES (?,?,?,?,?,?)", (job_id, metric["source"], started, now(), "error", json.dumps(job)))
                continue
            old = next((m for m in previous.get("metrics", []) if m["id"] == metric["id"]), {})
            entry = dict(metric, observations=prior["observations"], version_id=prior["id"], retrieved_at=prior["retrieved_at"], last_verified_at=old.get("last_verified_at"), publication_date=prior.get("publication_date"), source_metadata=prior["metadata"], stale=True)
        analysis_key = entry["version_id"] + "-" + MODEL_VERSION
        if analysis_key not in analyses or mode in ("weekly", "monthly", "all"):
            analyses[analysis_key] = analyze(entry["observations"], metric["bounds"])
        entry["analysis"] = analyses[analysis_key]
        entry["analysis_version"] = analysis_key
        output.append(entry)
        jobs.append(job)
        db.execute("INSERT INTO ingestion_jobs VALUES (?,?,?,?,?,?)", (job_id, metric["source"], started, now(), job["status"], json.dumps(job)))
    if not output:
        db.commit()
        raise RuntimeError("No valid current or preserved metrics; public snapshot was not replaced")
    db.execute("UPDATE research_publications SET verification_status='quarantined' WHERE publication_date>?", (date.today().isoformat(),))
    publications = [p for p in previous.get("publications", []) if p.get("publication_date") and p["publication_date"] <= date.today().isoformat()]
    if discover_publications:
        try:
            publications, _ = discover(fetcher)
            for item in publications:
                db.execute("INSERT INTO research_publications VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (item["id"], item["title"], item["category"], item["url"], item["publication_date"], item["retrieved_at"], "discovered", json.dumps(item)))
            for source in CONFIG["sources"]:
                if source["id"] == "crossref":
                    source["status"] = "tested"
            jobs.append({"source": "crossref", "status": "ok", "records": len(publications), "finished_at": now()})
        except Exception as exc:
            jobs.append({"source": "crossref", "status": "error", "error": str(exc)[:300], "finished_at": now()})
    registry = read_json(DATA / "predictions.json", [])
    today = date.today()
    scheduled = mode in ("all", "weekly", "monthly") or (mode == "auto" and today.weekday() == 0)
    for metric in output:
        forecast = metric["analysis"].get("forecast")
        if not forecast:
            continue
        model_id = digest([metric["id"], metric["analysis_version"]])[:24]
        db.execute("INSERT INTO forecast_models VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (model_id, metric["id"], metric["version_id"], now(), forecast["selected"], forecast["sample_size"], json.dumps(forecast["candidates"]), json.dumps(forecast["assumptions"])))
        if scheduled or not any(p["metric_id"] == metric["id"] for p in registry):
            for target, projection in forecast["targets"].items():
                if not projection or int(target) <= today.year:
                    continue
                for scenario, value in projection["scenarios"].items():
                    identity = digest([metric["id"], metric["version_id"], MODEL_VERSION, today.isocalendar()[:2], target, scenario])[:24]
                    if any(p["id"] == identity for p in registry):
                        continue
                    older = [p for p in registry if p["metric_id"] == metric["id"] and p["target_date"] == target + "-12-31" and p["scenario"] == scenario]
                    interval = projection.get("interval") if scenario == "baseline" else None
                    item = {"id": identity, "metric_id": metric["id"], "created_at": now(), "target_date": target + "-12-31", "scenario": scenario, "value": value, "unit": metric["unit"], "range": interval, "confidence_level": interval.get("level") if interval else None, "model": forecast["selected"], "model_id": model_id, "version_id": metric["version_id"], "revises": older[-1]["id"] if older else None, "assumptions": forecast["assumptions"], "evidence": {"source": metric["source"], "training_start": forecast["training_start"], "training_end": forecast["training_end"]}, "status": "pending", "evaluations": []}
                    registry.append(item)
                    db.execute("INSERT INTO predictions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (identity, metric["id"], model_id, item["created_at"], item["target_date"], scenario, value, interval.get("lower") if interval else None, interval.get("upper") if interval else None, item["confidence_level"], item["revises"], json.dumps(item["assumptions"]), json.dumps(item["evidence"])))
    # Keep immutable prediction fields; append evaluation records rather than overwriting forecasts.
    for prediction in registry:
        metric = next((m for m in output if m["id"] == prediction["metric_id"]), None)
        actual = next((p for p in metric["observations"] if p["year"] == int(prediction["target_date"][:4])), None) if metric else None
        if actual and date.fromisoformat(prediction["target_date"]) <= today and not any(e["version_id"] == metric["version_id"] for e in prediction.get("evaluations", [])):
            prediction.setdefault("evaluations", []).append({"evaluated_at": now(), "value": actual["value"], "version_id": metric["version_id"], "absolute_error": abs(prediction["value"] - actual["value"])})
            prediction["status"] = "evaluated"
    for prediction in registry:
        for evaluation in prediction.get("evaluations", []):
            db.execute("INSERT INTO prediction_evaluations(prediction_id,evaluated_at,actual_value,actual_version_id,absolute_error) VALUES (?,?,?,?,?) ON CONFLICT(prediction_id,actual_version_id) DO NOTHING", (prediction["id"], evaluation["evaluated_at"], evaluation["value"], evaluation["version_id"], evaluation["absolute_error"]))
    bundle = {"schema_version": 1, "generated_at": now(), "categories": CONFIG["categories"], "groups": CONFIG["groups"], "sources": CONFIG["sources"], "metrics": output,
              "jobs": jobs, "issues": issues, "publications": publications, "predictions": registry,
              "composite": composite(output, CONFIG["groups"], CONFIG["composite_base_year"]),
              "relationships": read_json(ROOT / "relationships.json", []), "timeline": read_json(ROOT / "timeline.json", []),
              "reports": read_json(DATA / "approved-reports.json", []),
              "coverage_note": "Only registered, validated series are charted. Unrepresented categories remain explicit gaps. A daily check is not a new annual observation."}
    # Descriptive alerts are review prompts, never claims of statistical significance.
    bundle["change_alerts"] = []
    for metric in output:
        points = metric["observations"]
        if len(points) >= 2 and points[-2]["value"] != 0:
            change = (points[-1]["value"] / points[-2]["value"] - 1) * 100
            if abs(change) >= 25:
                bundle["change_alerts"].append({"metric": metric["id"], "year": points[-1]["year"], "percent": change, "note": "Latest consecutive observations differ by at least 25%; descriptive review threshold, not a significance test."})
    if mode in ("weekly", "all", "monthly") or (mode == "auto" and today.weekday() == 0):
        week = today.strftime("%G-W%V")
        summary = {"id": week, "created_at": now(), "status": "automated descriptive summary", "metrics": len(output), "observation_count": sum(len(m["observations"]) for m in output), "publication_discoveries": len(publications), "source_errors": len(issues), "change_alerts": bundle["change_alerts"], "note": "Snapshot coverage and mechanical change prompts; discoveries are unreviewed. No inference of technological acceleration or weekly observation frequency."}
        summary_path = DATA / "weekly" / (week + ".json")
        if not summary_path.exists():
            write_json(summary_path, summary)
    bundle["weekly_summaries"] = [read_json(p) for p in sorted((DATA / "weekly").glob("*.json"))][-12:]
    bundle["snapshot_id"] = digest({"versions": [m["version_id"] for m in output], "model_version": MODEL_VERSION, "reports": bundle["reports"], "relationships": bundle["relationships"], "timeline": bundle["timeline"], "publications": bundle["publications"]})[:24]
    if mode in ("monthly", "all") or (mode == "auto" and today.day == 1):
        month = (today.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
        report = make_report(bundle, month)
        report["content_hash"] = digest({"period": report["period"], "sections": report["sections"], "snapshot_id": report["snapshot_id"]})
        write_json(ROOT / "review-drafts" / (report["id"] + ".json"), report)
        db.execute("INSERT INTO reports VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING", (report["id"], month, report["title"], "draft", report["created_at"], json.dumps(report), None, None, None, 1))
    model_rows = db.execute("SELECT * FROM forecast_models").fetchall()
    write_json(DATA / "models.json", {r[0]: {"id": r[0], "metric_id": r[1], "version_id": r[2], "created_at": r[3], "name": r[4], "sample_size": r[5], "validation": json.loads(r[6]), "assumptions": json.loads(r[7])} for r in model_rows})
    write_json(DATA / "analysis.json", analyses)
    write_json(DATA / "predictions.json", registry)
    write_json(DATA / "public.json", bundle)
    db.execute("INSERT INTO public_snapshots VALUES (?,?,?) ON CONFLICT(id) DO NOTHING", (bundle["snapshot_id"], now(), json.dumps(bundle)))
    db.commit()
    backup = sqlite3.connect(CACHE / "backup.sqlite")
    db.backup(backup)
    backup.close()
    db.close()
    print(json.dumps({"snapshot": bundle["snapshot_id"], "metrics": len(output), "observations": sum(len(m["observations"]) for m in output), "errors": len(issues), "predictions": len(registry)}))
    return bundle


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("auto", "daily", "weekly", "monthly", "all"), default="auto")
    parser.add_argument("--skip-publications", action="store_true")
    args = parser.parse_args()
    run(args.mode, not args.skip_publications)
