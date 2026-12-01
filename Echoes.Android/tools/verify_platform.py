"""Offline Android product contracts; does not compile or run the application.

The baseline stores the original test/license fingerprints, not Git objects: a
fresh shallow checkout and a source ZIP can run the same checks as CI.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

import yaml

ROOT = Path(__file__).resolve().parents[2]
BASELINE = json.loads((Path(__file__).with_name("platform-baseline.json")).read_text())
NS = "{http://schemas.android.com/apk/res/android}"
checks = []


def xml(path):
    return ET.parse(ROOT / path).getroot()


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    checks.append(name)


shared = xml("Echoes.csproj")
android = xml("Echoes.Android/Echoes.Android.csproj")
manifest = xml("Echoes.Android/Properties/AndroidManifest.xml")
application, sdk = manifest.find("application"), manifest.find("uses-sdk")
check("Android application and SDK declared", application is not None and sdk is not None)
check("test library, not desktop executable", shared.findtext(".//OutputType") == "Library")
check("test library cannot publish", shared.findtext(".//IsPublishable") == "false")
check("Android application is executable", android.findtext(".//OutputType") == "Exe")
check("Android .NET target", android.findtext(".//TargetFramework") == "net10.0-android")
check("Android identity", android.findtext(".//ApplicationId") == manifest.get("package") == "com.cjl88615.it")
check("Android title", android.findtext(".//ApplicationTitle") == application.get(NS + "label") == "IT")
version = android.findtext(".//ApplicationDisplayVersion") or ""
version_code = android.findtext(".//ApplicationVersion") or ""
check("positive Android version code", version_code.isdecimal() and 0 < int(version_code) <= 2100000000)
check("valid Android display version", re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", version) is not None)
check("project/manifest version agreement", version == manifest.get(NS + "versionName") and version_code == manifest.get(NS + "versionCode"))
check("shared/Android version agreement", shared.findtext(".//Version") == version)
check("resource assembly preserved", android.findtext(".//AssemblyName") == "Echoes")
check("device ABIs preserved", android.findtext(".//RuntimeIdentifiers") == "android-arm64;android-arm")
check("APK is the Android output", android.findtext(".//AndroidPackageFormats") == "apk")
check("all Android permissions preserved", [e.get(NS + "name") for e in manifest.findall("uses-permission")] == BASELINE["android_permissions"])
check("Android SDK levels preserved", sdk.get(NS + "minSdkVersion") == BASELINE["min_sdk"] and sdk.get(NS + "targetSdkVersion") == BASELINE["target_sdk"])
check("project minimum SDK agreement", android.findtext(".//SupportedOSPlatformVersion") == BASELINE["min_sdk"])
check("Android backup remains disabled", application.get(NS + "allowBackup") == "false")
check("Android data extraction rules retained", application.get(NS + "dataExtractionRules") == "@xml/data_extraction_rules" and (ROOT / "Echoes.Android/Resources/xml/data_extraction_rules.xml").is_file())
check("Android launcher icon retained", application.get(NS + "icon") == "@mipmap/it_icon" and (ROOT / "Echoes.Android/Resources/mipmap-anydpi/it_icon.xml").is_file())
check("Android entry is in solution", '"Echoes.Android\\Echoes.Android.csproj"' in (ROOT / "Echoes.sln").read_text(encoding="utf-8-sig"))
check("desktop/Apple entrypoints removed", all(not (ROOT / p).exists() for p in ["Desktop", "Echoes.iOS", "packaging", "docs/apple", "Program.cs", "app.manifest"]))
check("unused desktop assets removed", all(not (ROOT / "Assets" / p).exists() for p in ["echoes.ico", "echoes-windows.ico", "logo.icns", "logo.png", "echoes.mp4", "avalonia-logo.ico"]))
check("original MIT license unchanged", hashlib.sha256((ROOT / "LICENSE").read_bytes()).hexdigest() == BASELINE["license_sha256"])
check("offline MIT license agrees", (ROOT / "LICENSE").read_bytes() == (ROOT / "Assets/Localization/LICENSE.txt").read_bytes())
check("required shared source roots retained", all((ROOT / p).is_dir() for p in ["Helpers", "ViewModels", "Views", "Assets", "Styles"]))

# Preserve the original test suite; new regression tests may be added alongside it.
# Helpers intentionally are not frozen: improvements are covered by actual tests.
for path, expected in BASELINE["original_tests"].items():
    check("unchanged original test: " + path, (ROOT / path).is_file() and hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected)

packages = xml("Directory.Packages.props")
check("central package versions enabled", packages.findtext(".//ManagePackageVersionsCentrally") == "true")
versions = {p.get("Include"): p.get("Version") for p in packages.findall(".//PackageVersion")}
for project in ["Echoes.csproj", "Echoes.Android/Echoes.Android.csproj", "Echoes.Tests/Echoes.Tests.csproj", "tools/IT.UiChecks/IT.UiChecks.csproj"]:
    references = xml(project).findall(".//PackageReference")
    check("central dependencies: " + project, all(p.get("Include") in versions and p.get("Version") is None for p in references))
    check("no desktop runtime package: " + project, all(p.get("Include") != "Avalonia.Desktop" for p in references))
check("Avalonia app/test/headless versions agree", len({v for p, v in versions.items() if p.startswith("Avalonia") and p != "Avalonia.Controls.WebView"}) == 1)

workflows = sorted((ROOT / ".github/workflows").glob("*.yml"))
check("only Android and regression workflows", [p.name for p in workflows] == ["android.yml", "tests.yml"])
workflow_data = {}
for path in workflows:
    # BaseLoader preserves GitHub's `on` key (YAML 1.1 otherwise parses it as true).
    workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
    workflow_data[path.name] = workflow
    check(path.name + " manual dispatch", "workflow_dispatch" in workflow["on"])
    check(path.name + " no privileged pull-request event", "pull_request_target" not in workflow["on"])
    check(path.name + " read-only permissions", workflow["permissions"] == {"contents": "read"})
    for job in workflow["jobs"].values():
        if "runs-on" in job:
            check(path.name + " Linux runner", job["runs-on"] == "ubuntu-latest")
        for step in job.get("steps", []):
            action = step.get("uses", "")
            if action:
                check(path.name + " pinned action: " + action.split("@")[0], re.fullmatch(r"[^@]+@[0-9a-f]{40}", action) is not None)

android_job = workflow_data["android.yml"]["jobs"]["android"]
check("Android build depends on regression", android_job["needs"] == "regression")
secret_steps = [step for step in android_job["steps"] if "secrets." in json.dumps(step)]
check("signing credentials confined to one step", len(secret_steps) == 1)
check("PR and nondefault branches cannot sign", "github.event_name != 'pull_request'" in secret_steps[0].get("if", "") and "github.event.repository.default_branch" in secret_steps[0].get("if", ""))
check("APK manifest verified in CI", any("scripts/android_artifacts.py" in step.get("run", "") for step in android_job["steps"]))
tests_job = workflow_data["tests.yml"]["jobs"]["tests"]
check("live LAN tests remain enabled in CI", tests_job["env"].get("ECHOES_TESTS_LAN") == "1")
check("privileged capture and LAN tests retained", any('sudo -E env ECHOES_TESTS_LAN="$ECHOES_TESTS_LAN" "$(command -v dotnet)"' in step.get("run", "") for step in tests_job["steps"]))
net10 = next(step for step in tests_job["steps"] if step.get("name") == "Tests (.NET 10)")
check("NET 10 test host cannot roll to a newer major", '--fx-version "$it_test_runtime" --roll-forward Disable' in net10.get("run", "") and '/^10\\.' in net10.get("run", ""))
check("private UI profiles excluded from artifacts", any("!tools/IT.UiChecks/evidence/**/isolated-profile*/**" in step.get("with", {}).get("path", "") for step in tests_job["steps"]))

# A source ZIP has no Git metadata; checks above remain complete without it.
if (ROOT / ".git").exists():
    check("diff whitespace", subprocess.run(["git", "diff", "--check"], cwd=ROOT).returncode == 0)
print(json.dumps({"result": "PASS", "kind": "STATIC_ONLY", "baseline": BASELINE["source_commit"],
                  "checks": checks, "check_count": len(checks),
                  "original_test_cs_files": len(BASELINE["original_tests"]),
                  "runtime_tests": "Separate .NET and UI checks required; this command is static-only"}, indent=2))
