"""Keep the Worker setup schema identical to the canonical SQLite/D1 schema."""
import json
from pathlib import Path
import sqlite3
ROOT=Path(__file__).resolve().parents[1]
def generate():
    statements=[];pending=''
    for line in (ROOT/'exponential-index/schema.sql').read_text(encoding='utf-8').splitlines():
        pending+=line+'\n'
        if sqlite3.complete_statement(pending):
            if not pending.strip().startswith('PRAGMA'):statements.append(pending.strip())
            pending=''
    if pending.strip():raise ValueError('Incomplete schema')
    return '// Generated from schema.sql; regenerate with scripts/build_setup_schema.py.\nexport const schemaStatements = '+json.dumps(statements,ensure_ascii=True,indent=2)+';\n'
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
    path=ROOT/'exponential-index/server/setup-schema.mjs';generated=generate()
    if args.check:
        if path.read_text(encoding='utf-8')!=generated:raise SystemExit('Worker setup schema is out of date')
    else:path.write_text(generated,encoding='utf-8')
