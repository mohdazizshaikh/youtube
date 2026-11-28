"""Optional actual Chromium localhost UI smoke; requires Playwright and Chromium.
Uses an isolated synthetic DB; never invokes external providers or upload.
Run from repository root: python docs/evidence/MASS_COMPLETION_LAUNCH_2026-11-28/browser_smoke.py
"""
import json, os, socket, subprocess, sys, tempfile, time, urllib.request
from datetime import date, timedelta
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

with tempfile.TemporaryDirectory(prefix='viralos-browser-smoke-') as directory:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    env={**os.environ,'VIRALOS_DB':str(Path(directory)/'test.sqlite'),'VIRALOS_ENABLE_PRIVATE_UPLOAD':'0','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'}
    with open(Path(directory)/'server.log','w') as server_log:
        server=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port)],env=env,stdout=server_log,stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                try:
                    if urllib.request.urlopen(url+'/health',timeout=1).status==200:break
                except OSError:time.sleep(.1)
            else:raise RuntimeError('Local test server did not start')
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get('VIRALOS_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
                page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(url+'/') else route.abort())
                page.goto(url);expect(page.locator('#capabilities')).to_contain_text('CPU available')
                page.locator('#channel-form [name=name]').fill('Synthetic Cricket Browser Smoke')
                page.locator('#channel-form button').click();expect(page.locator('#channels option')).to_have_count(2)
                page.locator('#project-form [name=title]').fill('Synthetic original sports project')
                page.locator('#project-form [name=original_angle]').fill('Browser test of owner-transcribed source and original arithmetic')
                page.locator('#project-form button').click();expect(page.locator('#projects option')).to_have_count(2)
                expect(page.locator('#summary')).to_contain_text('Publish ready: NO')
                page.locator('#source-form [name=url]').fill('https://example.org/synthetic-browser-source')
                page.locator('#source-form [name=publisher]').fill('Synthetic example')
                obs={'sport':'cricket','fixture_id':'browser-fixture','season':2026,'match_date':'2026-11-01','team':'Example A','opponent':'Example B','innings':1,'runs':72,'wickets':2,'overs':'10.3'}
                page.locator('#source-form [name=excerpt]').fill(json.dumps(obs))
                page.locator('#source-form button').click();expect(page.locator('#source-id')).not_to_have_text('none')
                page.locator('#sports-sources').click();expect(page.locator('#sports-source option')).to_have_count(2)
                page.locator('#sports-source').select_option(index=1);page.locator('#sports-preview').click();expect(page.locator('#sports-result')).to_contain_text('63');expect(page.locator('#sports-record')).to_be_enabled()
                page.locator('#sports-record').click();expect(page.locator('#claims')).to_contain_text('UNREVIEWED');expect(page.locator('#claims')).to_contain_text('6.86')
                print('PASS actual browser source -> pinned calculation -> UNREVIEWED claim')
                d=(date.today()-timedelta(days=1)).isoformat()
                entry=page.locator('#finance-entry');entry.locator('[name=period_start]').fill(d);entry.locator('[name=period_end]').fill(d)
                entry.locator('[name=amount_minor_units]').fill('6000');entry.locator('[name=kind]').select_option('SAVINGS_TRANSFER');entry.locator('[name=source_reference]').fill('synthetic-transfer');entry.locator('[name=note]').fill('Synthetic transfer, no real money')
                entry.locator('button').click();expect(page.locator('#finance-result')).to_contain_text('6000')
                q=page.locator('#finance-quote');q.locator('[name=amount_minor_units]').fill('20000');q.locator('[name=quote_date]').fill(d);q.locator('[name=source_reference]').fill('synthetic-hardware-quote');q.locator('[name=note]').fill('Synthetic hardware quote')
                q.locator('button').click();expect(page.locator('#finance-result')).to_contain_text('14000')
                print('PASS actual browser ledger and owner hardware quote, recorded shortfall 14000 minor units')
                # The existing analytics intake form supplies observed rows.
                dates=[(date.today()-timedelta(days=x)).isoformat() for x in (10,9,6,5)]
                analytics=page.locator('#analytics-form');analytics.locator('[name=format]').select_option('SHORT')
                for day,views in zip(dates,(10,20,30,40)):
                    analytics.locator('[name=report_date]').fill(day);analytics.locator('[name=views]').fill(str(views))
                    with page.expect_response(lambda r:r.url.endswith('/api/analytics/owner-entry') and r.request.method=='POST') as response:analytics.locator('button').click()
                    assert response.value.status==200
                comp=page.locator('#comparison-form');comp.locator('[name=hypothesis]').fill('Compare two synthetic recorded windows');comp.locator('[name=baseline_start]').fill(dates[0]);comp.locator('[name=comparison_start]').fill(dates[2]);comp.locator('[name=days]').fill('2')
                comp.locator('button[value=save]').click();expect(page.locator('#comparison-result')).to_contain_text('OBSERVED_NOT_CAUSAL');expect(page.locator('#comparison-result')).to_contain_text('"absolute_change": 40')
                page.locator('#comparison-history').click();expect(page.locator('#comparison-result')).to_contain_text('historical_snapshot')
                print('PASS actual browser owner analytics -> observed comparison -> saved historical record')
                assert not errors,errors
                print('PASS no uncaught browser JavaScript errors; Chromium',browser.version)
                browser.close()
        finally:
            server.terminate();server.wait(timeout=15)
