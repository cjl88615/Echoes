#!/usr/bin/env python3
"""Validate the built APK against the Android project and collect auditable artifacts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def find_build_tools(sdk, *required):
    """Use the newest complete stable toolset; 9.x must not sort after 36.x."""
    if not sdk:
        raise ValueError("Set ANDROID_HOME or pass --sdk with the Android SDK directory")
    candidates = []
    for directory in (Path(sdk) / "build-tools").glob("*"):
        if re.fullmatch(r"\d+\.\d+\.\d+", directory.name) and all((directory / name).is_file() for name in required):
            candidates.append(directory)
    if not candidates:
        raise ValueError("No complete stable Android build-tools installation: " + ", ".join(required))
    return max(candidates, key=lambda path: tuple(map(int, path.name.split("."))))


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def project_metadata(root=ROOT):
    project = ET.parse(root / "Echoes.Android/Echoes.Android.csproj").getroot()
    sdk = ET.parse(root / "Echoes.Android/Properties/AndroidManifest.xml").getroot().find("uses-sdk")
    version = project.findtext(".//ApplicationDisplayVersion")
    if not version or not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", version):
        raise ValueError("ApplicationDisplayVersion must be a safe semantic version")
    abi_map = {"android-arm64": "arm64-v8a", "android-arm": "armeabi-v7a"}
    rids = (project.findtext(".//RuntimeIdentifiers") or "").split(";")
    return {
        "package_id": project.findtext(".//ApplicationId"),
        "application_label": project.findtext(".//ApplicationTitle"),
        "version_name": version,
        "version_code": project.findtext(".//ApplicationVersion"),
        "min_sdk": sdk.get(ANDROID_NS + "minSdkVersion"),
        "target_sdk": sdk.get(ANDROID_NS + "targetSdkVersion"),
        "abis": sorted(abi_map[rid] for rid in rids),
    }


def parse_badging(text):
    package = re.search(r"^package:\s*(.*)$", text, re.MULTILINE)
    if not package:
        raise ValueError("aapt2 did not report APK package metadata")
    attributes = dict(re.findall(r"(\w+)='([^']*)'", package.group(1)))

    def value(*names):
        for name in names:
            match = re.search(r"^" + re.escape(name) + r":'([^']*)'", text, re.MULTILINE)
            if match:
                return match.group(1)
        raise ValueError("aapt2 did not report " + " / ".join(names))

    # Recent aapt2 versions omit application-label for a literal manifest label;
    # the application record still contains the actual default label.
    try:
        label = value("application-label")
    except ValueError:
        application = re.search(r"^application:\s*(.*)$", text, re.MULTILINE)
        app_attributes = dict(re.findall(r"(\w+)='([^']*)'", application.group(1))) if application else {}
        if "label" not in app_attributes:
            raise ValueError("aapt2 did not report an application label") from None
        label = app_attributes["label"]

    native = re.search(r"^native-code:\s*(.*)$", text, re.MULTILINE)
    return {
        "package_id": attributes.get("name"),
        "application_label": label,
        "version_name": attributes.get("versionName"),
        "version_code": attributes.get("versionCode"),
        "min_sdk": value("minSdkVersion", "sdkVersion"),
        "target_sdk": value("targetSdkVersion"),
        "abis": sorted(re.findall(r"'([^']*)'", native.group(1))) if native else [],
        "permissions": sorted(set(re.findall(r"^uses-permission(?:-sdk-\d+)?:\s*name='([^']+)'", text, re.MULTILINE))),
    }


def validate_metadata(actual, expected):
    errors = [f"{key}: expected {value!r}, got {actual.get(key)!r}" for key, value in expected.items() if actual.get(key) != value]
    if errors:
        raise ValueError("APK does not match the Android project:\n" + "\n".join(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Built APK to validate and collect")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts")
    parser.add_argument("--unsigned", action="store_true", help="Label the artifact unsigned; never claim signature verification")
    parser.add_argument("--sdk", default=os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT"))
    parser.add_argument("--github-output", type=Path, help="Append validated version and artifact paths to this GitHub step output")
    args = parser.parse_args()
    if not args.input.is_file() or not args.input.stat().st_size:
        parser.error("APK is missing or empty")
    try:
        expected = project_metadata()
        tools = find_build_tools(args.sdk, "aapt2", "apksigner", "zipalign")
        with zipfile.ZipFile(args.input) as archive:
            corrupt = archive.testzip()
            if corrupt:
                raise ValueError("APK ZIP CRC failed: " + corrupt)
        badging = subprocess.check_output([str(tools / "aapt2"), "dump", "badging", str(args.input)], text=True)
        actual = parse_badging(badging)
        validate_metadata(actual, expected)
        if not args.unsigned:
            subprocess.run([str(tools / "apksigner"), "verify", "--min-sdk-version", expected["min_sdk"], str(args.input)], check=True)
            subprocess.run([str(tools / "zipalign"), "-c", "-P", "16", "4", str(args.input)], check=True)
        args.output.mkdir(parents=True, exist_ok=True)
        stem = "IT-" + expected["version_name"]
        output = args.output / (stem + ("-unsigned" if args.unsigned else "") + ".apk")
        if args.input.resolve() != output.resolve():
            shutil.copy2(args.input, output)
        for name in ("LICENSE", "THIRD-PARTY-NOTICES.md"):
            shutil.copy2(ROOT / name, args.output / name)
        info = {**actual, "file": output.name, "bytes": output.stat().st_size, "sha256": sha256(output),
                "signature_verified": not args.unsigned, "zip_alignment_16k_verified": not args.unsigned,
                "build_tools": tools.name, "source_commit": os.environ.get("GITHUB_SHA")}
        (args.output / "build-info.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
        (args.output / "SHA256SUMS").write_text(info["sha256"] + "  " + output.name + "\n", encoding="utf-8")
        warning = args.output / "SIGNING-REQUIRED.txt"
        if args.unsigned:
            warning.write_text("Unsigned build: not installable and not a release. Configure the repository signing secrets or use your own development signing identity.\n", encoding="utf-8")
        else:
            warning.unlink(missing_ok=True)
        if args.github_output:
            with args.github_output.open("a", encoding="utf-8") as stream:
                stream.write("version=" + expected["version_name"] + "\n")
                stream.write("unsigned_apk=" + str(args.output / (stem + "-unsigned.apk")) + "\n")
                stream.write("signed_apk=" + str(args.output / (stem + ".apk")) + "\n")
        print(json.dumps(info, indent=2))
    except (ValueError, KeyError, OSError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
