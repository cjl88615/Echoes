#!/usr/bin/env python3
"""Real Avalonia UI/resource checks with independent process restore and isolated data."""
import datetime, hashlib, json, os, pathlib, shutil, subprocess, sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent.parent
OUT=HERE/'evidence'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
# Enforce the owner's NAS policy when executing on that workspace, without making CI host-dependent.
if str(ROOT).startswith('/root/taliabudrive/'):
    m=json.loads(subprocess.check_output(['findmnt','-J','-t','cifs','-T',str(ROOT),'-o','SOURCE,FSTYPE']))['filesystems'][0]
    assert m=={'source':'//192.168.0.25/智能体工作台','fstype':'cifs'}
OUT.mkdir(parents=True)
env=os.environ.copy()
cache='/root/.hermes/cache/it-android-build'
if pathlib.Path(cache).exists() and not env.get('GITHUB_ACTIONS'):
    for k,v in {'NUGET_PACKAGES':cache+'/nuget','DOTNET_CLI_HOME':cache+'/home','TMPDIR':cache+'/tmp'}.items(): env.setdefault(k,v)
env.update(DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1')
dotnet=env.get('IT_DOTNET') or shutil.which('dotnet') or cache+'/dotnet/dotnet'
paths=[p for p in ROOT.rglob('*') if p.is_file() and '.git' not in p.parts and not {'bin','obj','evidence'}.intersection(p.relative_to(ROOT).parts) and (p.suffix in ('.cs','.axaml','.csproj') or p.name in ('ui.json','LICENSE.txt'))]
manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
source={'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'sha256':manifest}
(OUT/'source.json').write_text(json.dumps(source,indent=2))
commands=[]
def run(name,args):
    with (OUT/(name+'.log')).open('w') as f: r=subprocess.run(args,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=240)
    commands.append({'name':name,'argv':args,'exit_code':r.returncode}); print(name,r.returncode,flush=True); return r.returncode
exitcode=run('build',[dotnet,'build',str(HERE/'IT.UiChecks.csproj'),'-c','Release','--nologo'])
if not exitcode:
    fence=['unshare','-n','--'] if os.geteuid()==0 else ['sudo','-n','unshare','-n','--']
    dll=HERE/'bin/Release/net8.0/IT.UiChecks.dll'
    for phase in ('fresh','restore-en','restore-zh'):
        code=run(phase,fence+[dotnet,str(dll),phase,str(OUT/'isolated-profile'),str(OUT/(phase+'.json'))]); exitcode=exitcode or code
reports=[json.loads(p.read_text()) for p in OUT.glob('*.json') if p.name in ('fresh.json','restore-en.json','restore-zh.json')]
summary={'evidence':str(OUT),'source_commit':source['commit'],'commands':commands,'passed':sum(r['passed'] for r in reports),'failed':sum(r['failed'] for r in reports),'total':sum(r['total'] for r in reports),'processes':len(reports),'exit_code':exitcode,'source_unchanged':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in manifest.items())}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)); print(json.dumps(summary,indent=2))
sys.exit(exitcode or (0 if summary['source_unchanged'] and len(reports)==3 else 2))
