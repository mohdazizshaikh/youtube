"""Build a separate, offline Increment 093 runtime from a verified 014 snapshot.
Never upgrades the input database or invents missing numbered migration history.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
INCREMENT_PIN = 'd83e309be1c78a0d24d93c037071dcec04e40b18489ff854a40e42d539b37f02'
CALLBACKS = {'060': 'production_lineage_migration', '076': 'four_origin_lineage_migration', '083': 'multilingual_upload_lineage_migration'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def schema(c):
    return digest(json.dumps(c.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall(), ensure_ascii=False, separators=(',', ':')).encode())


def rows(c, tables):
    """Exact multiset fingerprints including blobs, duplicate rows and NULLs."""
    out = {}
    for table in sorted(tables):
        hashes = []
        for row in c.execute('SELECT * FROM ' + quote(table)):
            h = hashlib.sha256()
            for value in row:
                raw = value if isinstance(value, bytes) else repr(value).encode('utf8')
                h.update(type(value).__name__.encode() + b':' + str(len(raw)).encode() + b':' + raw)
            hashes.append(h.digest())
        out[table] = [len(hashes), digest(b''.join(sorted(hashes)))]
    return out


def check(c):
    if c.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
        raise ValueError('SQLite integrity check failed')
    if c.execute('PRAGMA foreign_keys').fetchone() != (1,) or c.execute('PRAGMA foreign_key_check').fetchone():
        raise ValueError('Foreign key check failed')
    for name, in c.execute("SELECT name FROM sqlite_master WHERE type='view'"):
        c.execute('SELECT * FROM ' + quote(name) + ' LIMIT 0')


def build(source, increment, output, *, reference_r012=False):
    from tools.probe_recovery_integration import verify_increment
    source = Path(source).resolve(strict=True)
    if not source.is_file():
        raise ValueError('Regular SQLite source file required')
    increment, manifest = verify_increment(increment)
    if digest((increment/'INCREMENT_MANIFEST.json').read_bytes()) != INCREMENT_PIN:
        raise ValueError('Unrecognized Increment 093 manifest')
    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError('New output directory required')
    output.mkdir(mode=0o700)
    try:
        (output/'app').mkdir(); (output/'sql').mkdir(); (output/'tools').mkdir()
        for f in (ROOT/'app').glob('*.py'):
            if f.name != 'main.py':
                shutil.copyfile(f, output/'app'/f.name)
        (output/'app/static').mkdir()
        shutil.copyfile(ROOT/'app/static/recovery_runtime.html', output/'app/static/recovery_runtime.html')
        shutil.copyfile(ROOT/'app/static/recovery_runtime.js', output/'app/static/recovery_runtime.js')
        shutil.copyfile(ROOT/'app/static/recovery_narration_versions.js', output/'app/static/recovery_narration_versions.js')
        shutil.copyfile(ROOT/'app/static/recovery_restore_controls.js', output/'app/static/recovery_restore_controls.js')
        shutil.copyfile(ROOT/'app/static/recovery_batch_controls.js', output/'app/static/recovery_batch_controls.js')
        shutil.copyfile(ROOT/'app/static/recovery_caption_controls.js', output/'app/static/recovery_caption_controls.js')
        for f in (ROOT/'sql').glob('*.sql'):
            shutil.copyfile(f, output/'sql'/f.name)
        for name in sorted(manifest):
            p = Path(name)
            if p.parent == Path('app') and p.suffix == '.py':
                target = output/p
                if target.exists():
                    raise ValueError('Module collision: ' + name)
                shutil.copyfile(increment/p, target)
            elif p.parent == Path('sql') and p.suffix == '.sql':
                shutil.copyfile(increment/p, output/p)
        shutil.copyfile(increment/'recovery_030/sql/030_localized_private_upload.sql', output/'sql/030_reconstructed.sql')
        (output/'sql/recovery').mkdir()
        for name in ('R006_fresh_narration.sql','R007_visual_draft.sql','R008_production_jobs.sql','R009_stock_discovery.sql','R010_visual_revisions.sql','R012_pipeline.sql','R013_large_visuals.sql','R016_render_versions.sql','R021_narration_versions.sql'):
            shutil.copyfile(ROOT/'sql/recovery'/name, output/'sql/recovery'/name)
        shutil.copyfile(__file__, output/'tools/build_recovery_runtime.py')
        shutil.copyfile(ROOT/'requirements.txt', output/'requirements.txt')
        # SQLite backup API includes committed WAL contents. The input is read-only.
        from contextlib import closing
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro', uri=True)) as original, closing(sqlite3.connect(output/'runtime.sqlite')) as clone:
            original.backup(clone)
        import subprocess
        env = {k:v for k,v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL','HOME','USERPROFILE','APPDATA','LOCALAPPDATA'}}
        result = subprocess.run([sys.executable, '-m', 'tools.build_recovery_runtime', '--apply-staged', *(['--reference-r012'] if reference_r012 else [])], cwd=output, env=env, capture_output=True, text=True, timeout=120)
        if result.returncode:
            raise ValueError('Staged database rejected: '+result.stderr[-2000:])
        return json.loads(result.stdout)
    except BaseException:
        shutil.rmtree(output)
        raise


def apply_staged(root, *, reference_r012=False):
    """Private child step. Accept only the fresh copy, with original ledger 001–014."""
    import importlib
    from app import db
    root = Path(root).resolve()
    if (root/'runtime.json').exists() or not (root/'runtime.sqlite').is_file() or (root/'runtime.sqlite').is_symlink():
        raise ValueError('Fresh regular staged database required')
    with sqlite3.connect(root/'runtime.sqlite') as c:
        c.execute('PRAGMA foreign_keys=ON')
        expected = [(num, digest((root/'sql'/name).read_text(encoding='utf8').encode())) for num,name in db.MIGRATIONS]
        actual = c.execute('SELECT version,checksum_sha256 FROM schema_migrations ORDER BY version').fetchall()
        if actual != expected:
            raise ValueError('Input must have exact original 001–014 ledger')
        check(c)
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        before = rows(c, tables)
        applied = {}
        files = sorted(f for f in (root/'sql').glob('*.sql') if 30 <= int(f.name[:3]) <= 87)
        if [int(f.name[:3]) for f in files] != list(range(30,88)):
            raise ValueError('Missing or duplicate recovery migration')
        for f in files:
            sql = f.read_text(encoding='utf8'); pin = digest(sql.encode())
            if f.name[:3] in CALLBACKS:
                importlib.import_module('app.'+CALLBACKS[f.name[:3]]).apply(c, sql, pin, record=False)
            else:
                c.executescript(sql)
            c.commit(); applied[f.name] = pin
        recovery_sql=(root/'sql/recovery/R006_fresh_narration.sql').read_text(encoding='utf8')
        c.executescript(recovery_sql);c.commit()
        visual_sql=(root/'sql/recovery/R007_visual_draft.sql').read_text(encoding='utf8')
        c.executescript(visual_sql);c.commit()
        job_sql=(root/'sql/recovery/R008_production_jobs.sql').read_text(encoding='utf8')
        c.executescript(job_sql);c.commit()
        stock_sql=(root/'sql/recovery/R009_stock_discovery.sql').read_text(encoding='utf8')
        c.executescript(stock_sql);c.commit()
        revision_sql=(root/'sql/recovery/R010_visual_revisions.sql').read_text(encoding='utf8')
        c.executescript(revision_sql);c.commit()
        pipeline_sql=(root/'sql/recovery/R012_pipeline.sql').read_text(encoding='utf8')
        c.executescript(pipeline_sql);c.commit()
        if not reference_r012:
            apply_r013(c,root)
            c.executescript((root/'sql/recovery/R016_render_versions.sql').read_text(encoding='utf8'))
            c.executescript((root/'sql/recovery/R021_narration_versions.sql').read_text(encoding='utf8'))
        check(c)
        if before != rows(c, tables):
            raise ValueError('Original table content changed; refusing recovery')
        receipt = {'schema':'VIRALOS_RECOVERY_RUNTIME_R003','increment_manifest_sha256':INCREMENT_PIN,'schema_sha256':schema(c),'migrations':applied,'recovery_migrations':{'R006':digest(recovery_sql.encode()),'R007':digest(visual_sql.encode()),'R008':digest(job_sql.encode()),'R009':digest(stock_sql.encode()),'R010':digest(revision_sql.encode()),'R012':digest(pipeline_sql.encode())},'baseline_tables':len(tables),'baseline_rows':sum(x[0] for x in before.values()),'baseline_rows_preserved':True,'original_030_recovered':False,'original_015_029_recovered':False,'publication_authorized':False}
    if not reference_r012:
        receipt['recovery_migrations']['R013']=digest((root/'sql/recovery/R013_large_visuals.sql').read_bytes())
        receipt['recovery_migrations']['R016']=digest((root/'sql/recovery/R016_render_versions.sql').read_bytes())
        receipt['recovery_migrations']['R021']=digest((root/'sql/recovery/R021_narration_versions.sql').read_bytes())
    (root/'runtime.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf8')
    return receipt


def apply_r013(c, root):
    names=['recovery_visual_assets','recovery_visual_revisions']
    before=rows(c,names)
    c.executescript((root/'sql/recovery/R013_large_visuals.sql').read_text(encoding='utf8'))
    if rows(c,names)!=before:
        raise ValueError('Visual migration changed saved media')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference-r012', action='store_true', help=argparse.SUPPRESS)
    p.add_argument('--apply-staged', action='store_true', help=argparse.SUPPRESS)
    p.add_argument('--source', type=Path); p.add_argument('--increment', type=Path); p.add_argument('--output', type=Path)
    a = p.parse_args()
    if a.apply_staged:
        print(json.dumps(apply_staged(ROOT,reference_r012=a.reference_r012)))
    elif all((a.source,a.increment,a.output)):
        print(json.dumps(build(a.source,a.increment,a.output),indent=2))
    else:
        p.error('source, increment and output required')
