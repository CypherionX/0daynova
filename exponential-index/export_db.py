"""Export normalized local records for first-time D1 seeding; no secrets."""
import sqlite3
from pathlib import Path
from pipeline import CACHE

def export(destination):
    db=sqlite3.connect(CACHE/'research.sqlite')
    tables=['sources','categories','metrics','dataset_versions','observations','research_publications','forecast_models','predictions','prediction_evaluations','reports','relationships','breakthrough_events','data_quality_issues','ingestion_jobs','audit_logs','public_snapshots']
    output=['-- Initial seed only. Apply schema.sql first. Review before executing.']
    for table in tables:
        order=' ORDER BY retrieved_at' if table=='dataset_versions' else ' ORDER BY created_at' if table=='predictions' else ''
        for row in db.execute('SELECT * FROM '+table+order):
            values=','.join(db.execute('SELECT quote(?)',(value,)).fetchone()[0] for value in row)
            output.append('INSERT OR IGNORE INTO '+table+' VALUES ('+values+');')
    Path(destination).write_text('\n'.join(output)+'\n',encoding='utf-8')
    db.close()

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('destination');args=parser.parse_args();export(args.destination)
