"""Clone a stopped R010/R012/R013/R016 staged runtime to the R021 schema.
Only SQLite contents are migrated; external paths and owner configuration are not copied.
"""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

from tools.build_recovery_runtime import ROOT, INCREMENT_PIN, build, check, rows, schema, digest, apply_r013
from tools.recovery_upgrade_plan import plan


def tables(c):
    return [x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]


def upgrade(source, increment, output, *, source_stopped=False):
    if source_stopped is not True:
        raise ValueError('Stop the source API and worker before cloning')
    source = Path(source).resolve(strict=True)
    output = Path(output).absolute()
    marker, database = source/'runtime.json', source/'runtime.sqlite'
    if any(not p.is_file() or p.is_symlink() for p in (marker, database)):
        raise ValueError('Regular staged marker and database required')
    prior = json.loads(marker.read_text(encoding='utf8'))
    if prior.get('schema') != 'VIRALOS_RECOVERY_RUNTIME_R003' or prior.get('increment_manifest_sha256') != INCREMENT_PIN or prior.get('publication_authorized') is not False:
        raise ValueError('Unrecognized staged runtime')
    if output.exists() or output.is_symlink() or not output.parent.is_dir() or source in output.resolve().parents:
        raise ValueError('New output directory outside source required')
    with tempfile.TemporaryDirectory(prefix='viralos-upgrade-') as tmp:
        tmp = Path(tmp); snapshot = tmp/'snapshot.sqlite'; baseline = tmp/'baseline.sqlite'
        with closing(sqlite3.connect(database.as_uri()+'?mode=ro', uri=True)) as original, closing(sqlite3.connect(snapshot)) as copy:
            original.backup(copy)
        with closing(sqlite3.connect(snapshot)) as c:
            c.execute('PRAGMA foreign_keys=ON'); check(c)
            if schema(c) != prior.get('schema_sha256'):
                raise ValueError('Source schema drift')
            if c.execute("SELECT 1 FROM recovery_production_jobs WHERE status='RUNNING'").fetchone():
                raise ValueError('Reconcile running production jobs before upgrading')
            names = tables(c); before = rows(c, names)
        # Generate a known reference, not a schema supplied by the old marker.
        env = dict(os.environ, VIRALOS_DB=str(baseline)); env.pop('PYTHONPATH', None)
        code = 'from app import db;db.initialize()'
        if 'recovery_localized_candidates' in names:
            code += ';from app import localized_release;localized_release.initialize()'
        if 'recovery_audit_jobs' in names:
            code += ';from app import recovery_jobs;recovery_jobs.initialize()'
        subprocess.run([sys.executable,'-c',code],cwd=ROOT,env=env,check=True,timeout=60)
        receipt = build(baseline,increment,output,reference_r012=True)
        try:
            expected = receipt['recovery_migrations']; old = prior.get('recovery_migrations')
            r013_pin=digest((output/'sql/recovery/R013_large_visuals.sql').read_bytes())
            r016_pin=digest((output/'sql/recovery/R016_render_versions.sql').read_bytes())
            r021_pin=digest((output/'sql/recovery/R021_narration_versions.sql').read_bytes())
            from_version,needs_pipeline,already_r013,already_r016=plan(expected,old,r013_pin,r016_pin)
            if prior.get('migrations') != receipt['migrations']:
                raise ValueError('Unknown recovered migration history')
            with closing(sqlite3.connect(output/'runtime.sqlite')) as reference:
                ledger = reference.execute('SELECT version,checksum_sha256 FROM schema_migrations ORDER BY version').fetchall()
                if needs_pipeline:
                    reference.execute('DROP TABLE recovery_pipeline_steps')
                if already_r013:
                    reference.execute('PRAGMA foreign_keys=ON');apply_r013(reference,output)
                if already_r016:reference.executescript((output/'sql/recovery/R016_render_versions.sql').read_text(encoding='utf8'))
                old_schema = schema(reference)
                if needs_pipeline:reference.executescript((output/'sql/recovery/R012_pipeline.sql').read_text(encoding='utf8'))
                if not already_r013:
                    reference.execute('PRAGMA foreign_keys=ON');apply_r013(reference,output)
                if not already_r016:reference.executescript((output/'sql/recovery/R016_render_versions.sql').read_text(encoding='utf8'))
                reference.executescript((output/'sql/recovery/R021_narration_versions.sql').read_text(encoding='utf8'))
                target_schema=schema(reference)
            with closing(sqlite3.connect(snapshot)) as c:
                if schema(c)!=old_schema or c.execute('SELECT version,checksum_sha256 FROM schema_migrations ORDER BY version').fetchall()!=ledger:
                    raise ValueError('Source schema or ledger differs from trusted reference')
                c.execute('PRAGMA foreign_keys=ON')
                if needs_pipeline:
                    c.executescript((output/'sql/recovery/R012_pipeline.sql').read_text(encoding='utf8'))
                check(c)
                if rows(c,names)!=before:
                    raise ValueError('Migration changed existing rows or produced unexpected schema')
                if not already_r013:apply_r013(c,output)
                if not already_r016:c.executescript((output/'sql/recovery/R016_render_versions.sql').read_text(encoding='utf8'))
                c.executescript((output/'sql/recovery/R021_narration_versions.sql').read_text(encoding='utf8'))
                check(c)
                if schema(c)!=target_schema:raise ValueError('Unexpected target schema')
                if rows(c,names)!=before:raise ValueError('Upgrade changed prior rows')
                receipt['schema_sha256']=schema(c)
                receipt['recovery_migrations']['R013']=r013_pin
                receipt['recovery_migrations']['R016']=r016_pin
                receipt['recovery_migrations']['R021']=r021_pin
                c.commit()
                with closing(sqlite3.connect(output/'runtime.sqlite')) as target:
                    c.backup(target)
            receipt.update(baseline_tables=prior['baseline_tables'],baseline_rows=prior['baseline_rows'],upgrade={'from':from_version,'preserved_tables':len(names),'preserved_rows':sum(v[0] for v in before.values()),'source_snapshot_preserved':True,'external_files_copied':False})
            (output/'runtime.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
            return receipt
        except BaseException:
            shutil.rmtree(output)
            raise


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','increment','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source-stopped',action='store_true',required=True)
    a=p.parse_args();print(json.dumps(upgrade(a.source,a.increment,a.output,source_stopped=a.source_stopped),indent=2))
