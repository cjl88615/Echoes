"""Read-only offline acceptance. Run: python3 scripts/test_localization.py"""
from pathlib import Path
import json,re,subprocess,hashlib,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1]
resources=json.loads((R/'Assets/Localization/ui.json').read_text())
refs=[]; files=[]
for p in sorted((R/'Views').rglob('*.axaml')):
 ET.fromstring(p.read_text()); files.append(str(p.relative_to(R)))
 refs += [(str(p.relative_to(R)),k) for k in re.findall(r'\{DynamicResource (Loc\.[a-f0-9]+)\}',p.read_text())]
assert all(k in resources for _,k in refs)
assert all(set(v)=={'en','zh-CN'} and all(isinstance(s,str) and s for s in v.values()) for v in resources.values())
for k,v in resources.items():
 assert re.findall(r'\{\d+[^}]*\}',v['en']) == re.findall(r'\{\d+[^}]*\}',v['zh-CN']),k
assert (R/'LICENSE').read_bytes()==subprocess.check_output(['git','show','df067c488bf7e329bf1381ceef1b4d1ab6dba2c7:LICENSE'],cwd=R)
assert (R/'LICENSE').read_bytes()==(R/'Assets/Localization/LICENSE.txt').read_bytes()
# Navigation identities and lazy hosts are session invariants, never translated.
shell=(R/'Views/MobileShellView.axaml').read_text()
base=subprocess.check_output(['git','show','df067c488bf7e329bf1381ceef1b4d1ab6dba2c7:Views/MobileShellView.axaml'],cwd=R).decode()
assert re.findall(r'<ctl:NavListItem Tag="([^"]+)"',shell)==re.findall(r'<ctl:NavListItem Tag="([^"]+)"',base)
assert shell.count('<Decorator')==base.count('<Decorator')
for p in ['ViewModels/MainWindowViewModel.cs','ViewModels/MainViewModel.About.cs']:
 assert 'SinaXhpm/Echoes' not in (R/p).read_text()
assert '/cjl88615/Echoes/releases/' in (R/'ViewModels/MainWindowViewModel.cs').read_text()
service=(R/'Helpers/LocalizationService.cs').read_text()
assert 'ProfileService.Instance.Flush();' in service and 'SetSetting(Setting, language)' in service
assert '.Replace(' not in service
assert 'LocalizationService.ApplySaved();' in (R/'App.axaml.cs').read_text()
assert all(s in (R/'Views/AboutView.axaml').read_text() for s in ['SelectChineseCommand','SelectEnglishCommand','LicenseText','IsLicenseOpen'])
assert 'Stop(' not in (R/'ViewModels/MainViewModel.Language.cs').read_text()
assert 'RefreshLanguage' in (R/'ViewModels/PingViewModel.Language.cs').read_text()
zh=sum(resources[k]['en']!=resources[k]['zh-CN'] for _,k in refs)
remaining=[{'path':p,'key':k,'text':resources[k]['en']} for p,k in refs if resources[k]['en']==resources[k]['zh-CN']]
summary={'xml_files':len(files),'unique_resource_keys':len(resources),'resource_references':len(refs),'chinese_translated_occurrences':zh,'unchanged_technical_or_untranslated_occurrences':len(remaining),'navigation_items':len(re.findall(r'<ctl:NavListItem Tag=',shell)),'license_sha256':hashlib.sha256((R/'LICENSE').read_bytes()).hexdigest(),'tests':'PASS (static only; no .NET/Android runtime executed)'}
print(json.dumps(summary,ensure_ascii=False,indent=2))
# Evidence output is opt-in, so default execution remains read-only.
import sys
if '--write-evidence' in sys.argv:
 (R/'scripts/localization-coverage.json').write_text(json.dumps({'summary':summary,'remaining':remaining},ensure_ascii=False,indent=2)+'\n')
