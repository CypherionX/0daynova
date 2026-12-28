"""Explicit editorial release; never called by scheduled ingestion."""
import argparse
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
from pipeline import DATA, ROOT, digest, read_json, write_json


def approve(path, reviewer, note, expected_hash):
    draft = read_json(Path(path))
    actual = digest({k: draft[k] for k in ('period', 'sections', 'snapshot_id')})
    if expected_hash != actual or draft.get('content_hash') != actual:
        raise ValueError('Content hash changed; review the current draft before approving')
    if len(reviewer.strip()) < 3 or len(note.strip()) < 12:
        raise ValueError('Named reviewer and substantive approval note required')
    if len(draft['sections']) != 13 or not all(s.get('title') and s.get('text') for s in draft['sections']):
        raise ValueError('Report requires all 13 sections')
    archive = read_json(DATA / 'approved-reports.json', [])
    if any(r.get('content_hash') == actual for r in archive):
        raise ValueError('This exact report is already approved')
    revision = 1 + sum(r['period'] == draft['period'] for r in archive)
    report = dict(draft, id=draft['id']+'-r'+str(revision), revision=revision, status='approved', reviewed_by=reviewer.strip(), review_note=note.strip(), reviewed_at=datetime.now(timezone.utc).isoformat())
    report['url'] = 'exponential-index/reports/'+report['id']+'.html'
    target = ROOT / 'reports' / (report['id']+'.html')
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError('Immutable report path already exists')
    esc = html.escape
    sections=''.join('<section><h2>'+esc(s['title'])+'</h2><p>'+esc(s['text']).replace('\n','<br>')+'</p></section>' for s in report['sections'])
    page='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(report['title'])+' | 0DayNova</title><link rel="stylesheet" href="../index.css"></head><body><header><a href="../../exponential-index.html#reports">0DayNova / Report archive</a></header><main><h1>'+esc(report['title'])+'</h1><p>Revision '+str(revision)+' · Reviewed by '+esc(reviewer)+' · '+esc(report['reviewed_at'])+'</p><p>'+esc(note)+'</p><p>Content SHA-256: '+actual+'</p>'+sections+'<p>Use your browser’s Print → Save as PDF to export this report.</p></main></body></html>'
    target.write_text(page,encoding='utf-8')
    write_json(target.with_suffix('.json'),report)
    archive.append(report)
    write_json(DATA / 'approved-reports.json',archive)
    audit=read_json(DATA / 'editorial-audit.json',[])
    audit.append({'action':'report_approved','report_id':report['id'],'reviewer':reviewer,'note':note,'content_hash':actual,'at':report['reviewed_at']})
    write_json(DATA / 'editorial-audit.json',audit)
    return report

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('draft');parser.add_argument('--reviewer',required=True);parser.add_argument('--note',required=True);parser.add_argument('--expected-hash',required=True)
    args=parser.parse_args()
    print(approve(args.draft,args.reviewer,args.note,args.expected_hash)['url'])
