"""Static platform contract checks; does NOT compile or run the C# tests."""
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE = "df067c488bf7e329bf1381ceef1b4d1ab6dba2c7"

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)

def xml(path):
    return ET.parse(ROOT / path).getroot()

checks = []
def check(name, condition):
    assert condition, name
    checks.append(name)

shared = xml("Echoes.csproj")
android = xml("Echoes.Android/Echoes.Android.csproj")
check("test library, not desktop executable", shared.findtext(".//OutputType") == "Library")
check("test library cannot publish", shared.findtext(".//IsPublishable") == "false")
check("no desktop runtime package", not any(p.get("Include") == "Avalonia.Desktop" for p in shared.findall(".//PackageReference")))
check("Android identity", android.findtext(".//ApplicationId") == "com.cjl88615.it")
check("Android title", android.findtext(".//ApplicationTitle") == "IT")
check("Android version", android.findtext(".//ApplicationVersion") == "1" and android.findtext(".//ApplicationDisplayVersion") == "1.0.0")
check("resource assembly preserved", android.findtext(".//AssemblyName") == "Echoes")
check("device ABIs preserved", android.findtext(".//RuntimeIdentifiers") == "android-arm64;android-arm")
ns = "{http://schemas.android.com/apk/res/android}"
m = xml("Echoes.Android/Properties/AndroidManifest.xml")
old = ET.fromstring(git("show", BASE + ":Echoes.Android/Properties/AndroidManifest.xml"))
application, sdk, old_sdk = m.find("application"), m.find("uses-sdk"), old.find("uses-sdk")
assert application is not None and sdk is not None and old_sdk is not None
check("manifest identity and label", m.get("package") == "com.cjl88615.it" and application.get(ns + "label") == "IT")
check("all Android permissions preserved", [e.attrib for e in m.findall("uses-permission")] == [e.attrib for e in old.findall("uses-permission")])
check("Android SDK levels preserved", sdk.attrib == old_sdk.attrib)
check("desktop/Apple entrypoints removed", all(not (ROOT / p).exists() for p in ["Desktop", "Echoes.iOS", "packaging", "docs/apple", "Program.cs", "app.manifest"]))
check("original MIT license unchanged", (ROOT / "LICENSE").read_bytes() == git("show", BASE + ":LICENSE"))
check("required shared source roots retained", all((ROOT / p).is_dir() for p in ["Helpers", "ViewModels", "Views", "Assets", "Styles"]))
# UI/branding changes are expected in this integrated product. Core helper implementations remain source-identical.
helper_paths = git("ls-tree", "-r", "--name-only", BASE, "Helpers").decode().splitlines()
for p in helper_paths:
    if p.endswith(".cs") and p != "Helpers/AppInfo.cs":
        check("unchanged network/shared helper: " + p, (ROOT / p).read_bytes() == git("show", BASE + ":" + p))
original_tests = git("ls-tree", "-r", "--name-only", BASE, "Echoes.Tests").decode().splitlines()
for p in original_tests:
    if p.endswith(".cs"):
        check("unchanged test: " + p, (ROOT / p).read_bytes() == git("show", BASE + ":" + p))
workflows = sorted((ROOT / ".github/workflows").glob("*.yml"))
check("only Android and regression workflows", [p.name for p in workflows] == ["android.yml", "tests.yml"])
# BaseLoader preserves GitHub's `on` key (YAML 1.1 otherwise interprets it as boolean).
for path in workflows:
    wf = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
    check(path.name + " manual dispatch", "workflow_dispatch" in wf["on"])
    for job in wf["jobs"].values():
        if "runs-on" in job:
            check(path.name + " Linux runner", job["runs-on"] == "ubuntu-latest")
    check(path.name + " read-only permissions", wf["permissions"] == {"contents": "read"})
check("diff whitespace", subprocess.run(["git", "diff", BASE, "--check"], cwd=ROOT).returncode == 0)
print(json.dumps({"result": "PASS", "kind": "STATIC_ONLY", "baseline": BASE,
                  "checks": checks, "check_count": len(checks),
                  "original_test_cs_files": sum(p.endswith(".cs") for p in original_tests),
                  "runtime_tests": "Separate .NET and UI checks required; this command is static-only"}, indent=2))
