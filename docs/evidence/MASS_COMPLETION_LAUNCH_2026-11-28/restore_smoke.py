"""Round-trip new Launch operator records through the existing SQLite backup/restore."""
import os, sys, tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root));sys.path.insert(0,str(root/'tests'))
from fastapi.testclient import TestClient
from app.main import app
import app.main as main
from app import db
from test_launch import post,seed
from test_mass_completion_launch import attach,CRICKET,ledger_entry,quote,compare_request,chan
from tools.offline_backup_restore import make_backup,verify_backup,restore_backup

with tempfile.TemporaryDirectory(prefix='viralos-launch-restore-') as d:
    p=Path(d);os.environ.update(VIRALOS_DB=str(p/'original.sqlite'),VIRALOS_ENABLE_PRIVATE_UPLOAD='0',VIRALOS_INTERNAL_TEST_CLIENT='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    main.OUT=p/'outputs'
    with TestClient(app) as c:
        project=seed(c);channel=chan(c,project)
        arg=attach(c,project,CRICKET)
        sport=f'/api/projects/{project}/sport-observations';finance=f'/api/channels/{channel}/finance';compare=f'/api/channels/{channel}/observation-comparisons'
        post(c,sport,arg);post(c,finance+'/entries',ledger_entry('owner-record',8000,'SAVINGS_TRANSFER'));post(c,finance+'/quotes',quote('owner-quote',30000));post(c,compare,compare_request())
        routes=(sport,finance,compare);before={route:c.get(route).json() for route in routes}
    archive=p/'snapshot.viralbackup.zip';make_backup(archive,db.path(),main.OUT);checked=verify_backup(archive);assert checked['migrations'][-1]=='014'
    restore_backup(archive,p/'restored');os.environ['VIRALOS_DB']=str(p/'restored/data/viral.db');main.OUT=p/'restored/outputs'
    with TestClient(app) as c:
        after={route:c.get(route).json() for route in routes}
    assert before==after
    print('PASS: 014 SQLite backup -> verified restore -> API readback preserves sport evidence, finance/quote and historical comparison records')
