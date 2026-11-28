from pathlib import Path
import sys,subprocess,os,concurrent.futures
from collections import Counter
ids=[l for l in Path('/mnt/data/mc3-evidence/collection.log').read_text().splitlines() if '::' in l]
files=Counter(x.split('::')[0] for x in ids if 'test_mass_completion_motion.py' not in x)
# Keep file-level fixtures and isolate test process DBs. Weight expensive media files from previous logs.
weight={'test_phase15q.py':140,'test_phase15z.py':95,'test_phase15k.py':86,'test_native_hindi_pilot.py':58,'test_mass_completion_builds.py':45,'test_phase15i.py':37,'test_phase15h.py':24,'test_bilingual_snapshot.py':13,'test_phase16b.py':10,'test_production_mix_pilot.py':16,'test_phase16a.py':10,'test_m25_bilingual_delivery.py':10,'test_pilot_pipeline.py':8}
groups=[[] for _ in range(3)];load=[0]*3
for f,n in sorted(files.items(),key=lambda kv:weight.get(Path(kv[0]).name,1)+kv[1]/100,reverse=True):
 i=min(range(3),key=lambda x:load[x]);groups[i].append(f);load[i]+=weight.get(Path(f).name,1)+n/100
print('groups',[(len(g),sum(files[f] for f in g),round(w,1)) for g,w in zip(groups,load)],flush=True)
def run(i):
 fs=sorted(groups[i]);Path(f'/mnt/data/mc3-evidence/full-{i+1}.files').write_text('\n'.join(fs)+'\n');e=os.environ.copy();e.update(VIRALOS_DB=f'/tmp/viralos-mc3-full-{i+1}.sqlite',VIRALOS_ENABLE_PRIVATE_UPLOAD='0',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',VIRALOS_REQUIRE_HINDI_PREVIEW='1')
 with open(f'/mnt/data/mc3-evidence/full-{i+1}.log','w') as f:
  p=subprocess.run([sys.executable,'-m','pytest','-q',*fs,'--durations=8'],env=e,stdout=f,stderr=subprocess.STDOUT);f.write(f'\nTEST_EXIT={p.returncode}\n')
 return p.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:print('RESULTS',list(ex.map(run,range(3))),flush=True)
