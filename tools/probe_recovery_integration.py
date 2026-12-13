"""Reproducible, isolated Increment 093 import and SQL dependency probe.

This is an engineering diagnostic, NOT a migration installer. It operates on
fresh temporary databases and never imports source from the owner's data tree.
The optional historical 030 fallback is explicitly marked reconstructed.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def verify_increment(root):
    root=Path(root).resolve(strict=True)
    manifest=json.loads((root/'INCREMENT_MANIFEST.json').read_text(encoding='utf8'))['files_sha256']
    if not isinstance(manifest,dict) or not manifest:raise ValueError('Invalid increment manifest')
    for name,expected in manifest.items():
        relative=Path(name);file=root/relative
        if relative.is_absolute() or '..' in relative.parts or not file.is_file() or file.is_symlink() or not file.resolve().is_relative_to(root):
            raise ValueError('Unsafe or missing source: '+name)
        if hashlib.sha256(file.read_bytes()).hexdigest()!=expected:raise ValueError('Source integrity mismatch: '+name)
    return root,manifest


CHILD=r'''
import hashlib,importlib,json,os,pathlib,sqlite3
from app import db
root=pathlib.Path.cwd();inc=root/'increment'
modules={}
for path in sorted((inc/'app').glob('*.py')):
    try:importlib.import_module('app.'+path.stem);modules[path.stem]='PASS'
    except Exception as exc:modules[path.stem]=type(exc).__name__+': '+str(exc)
callbacks={'060':'production_lineage_migration','076':'four_origin_lineage_migration','083':'multilingual_upload_lineage_migration'}

def probe(fallback):
    os.environ['VIRALOS_DB']=str(root/('with_fallback.sqlite' if fallback else 'original_only.sqlite'))
    db.initialize()
    with db.read() as base:
        current=sqlite3.connect(':memory:');base.backup(current)
    current.execute('PRAGMA foreign_keys=ON');results={}
    files=sorted((inc/'sql').glob('*.sql'))
    if fallback:files.insert(0,inc/'recovery_030/sql/030_localized_private_upload.sql')
    for file in files:
        # SQLite DDL and explicit COMMIT can escape a caller transaction. Each
        # attempt instead runs on a clone, which is discarded on any failure.
        attempt=sqlite3.connect(':memory:');current.backup(attempt);attempt.execute('PRAGMA foreign_keys=ON')
        sql=file.read_text(encoding='utf8');num=file.name[:3]
        try:
            if num in callbacks:
                m=importlib.import_module('app.'+callbacks[num]);m.apply(attempt,sql,hashlib.sha256(sql.encode('utf8')).hexdigest(),record=False)
            else:attempt.executescript(sql)
            if attempt.in_transaction:attempt.commit()
            if attempt.execute('PRAGMA foreign_keys').fetchone()[0]!=1:raise ValueError('FK enforcement disabled after migration')
            current.close();current=attempt;results[file.name]='EMPTY_SCRATCH_ACCEPTED'
        except Exception as exc:
            attempt.close();results[file.name]=type(exc).__name__+': '+str(exc)
    names={r[0] for r in current.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    missing={}
    for name in sorted(names):
        refs=sorted({r[2] for r in current.execute('PRAGMA foreign_key_list("'+name.replace('"','""')+'")') if r[2] not in names})
        if refs:missing[name]=refs
    bad_views={}
    for name, in current.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name"):
        try:current.execute('SELECT * FROM "'+name.replace('"','""')+'" LIMIT 0').fetchall()
        except sqlite3.Error as exc:bad_views[name]=str(exc)
    try:fk_count=len(current.execute('PRAGMA foreign_key_check').fetchall());fk_error=None
    except sqlite3.Error as exc:fk_count=None;fk_error=str(exc)
    current.close()
    return {'reconstructed_030_fallback_used':fallback,'migration_results':results,'missing_fk_parents':missing,'unresolvable_views':bad_views,'foreign_key_violations':fk_count,'foreign_key_check_error':fk_error,'empty_database_only':True,'owner_database_modified':False,'publication_authorized':False}
print(json.dumps({'imports':modules,'original_only':probe(False),'with_reconstructed_030':probe(True),'route_registration_performed':False,'limitations':['Original 015–030 history unavailable','Empty scratch only; no populated historical database or trigger execution acceptance','No provider, OAuth, or live publishing tests']},ensure_ascii=False))
'''


def run(increment):
    source,manifest=verify_increment(increment)
    with tempfile.TemporaryDirectory(prefix='viralos-recovery-probe-') as directory:
        overlay=Path(directory)
        shutil.copytree(ROOT/'app',overlay/'app',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        shutil.copytree(ROOT/'sql',overlay/'sql')
        (overlay/'increment/app').mkdir(parents=True);(overlay/'increment/sql').mkdir();(overlay/'increment/recovery_030/sql').mkdir(parents=True)
        for name in sorted(manifest):
            p=Path(name)
            if (p.parent==Path('app') and p.suffix=='.py') or (p.parent==Path('sql') and p.suffix=='.sql') or name=='recovery_030/sql/030_localized_private_upload.sql':
                target=overlay/'increment'/p;shutil.copyfile(source/p,target)
                if p.parent==Path('app'):
                    dest=overlay/p
                    if dest.exists():raise ValueError('Recovered module would overwrite baseline: '+name)
                    shutil.copyfile(target,dest)
        # Do not inherit provider secrets, owner DB, or module search overrides.
        env={k:v for k,v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL','HOME','USERPROFILE','APPDATA','LOCALAPPDATA'}}
        env.update(VIRALOS_DB=str(overlay/'probe.sqlite'),VIRALOS_ENABLE_PRIVATE_UPLOAD='0',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
        result=subprocess.run([sys.executable,'-c',CHILD],cwd=overlay,env=env,check=True,capture_output=True,text=True,timeout=90)
        report=json.loads(result.stdout);report['verified_increment_file_hashes']=len(manifest);return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('increment',type=Path);parser.add_argument('--report',type=Path);args=parser.parse_args()
    report=run(args.increment);text=json.dumps(report,indent=2,ensure_ascii=False)+'\n'
    if args.report:args.report.write_text(text,encoding='utf8')
    else:print(text,end='')
