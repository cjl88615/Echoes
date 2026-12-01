#!/usr/bin/env python3
"""Check real mobile UI/resources in isolated processes; optionally render README images."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def network_fence():
    # Keep network isolation mandatory. Root, unprivileged user namespaces and
    # passwordless sudo cover ordinary Linux development and hosted CI runners.
    candidates = [["unshare", "-n", "--"]] if os.geteuid() == 0 else [["unshare", "-Urn", "--"]]
    if os.geteuid() != 0 and shutil.which("sudo"):
        candidates.append(["sudo", "-n", "unshare", "-n", "--"])
    for command in candidates:
        try:
            result = subprocess.run(command + ["true"], capture_output=True, timeout=10)
            if result.returncode == 0:
                return command
        except (OSError, subprocess.TimeoutExpired):
            pass
    raise RuntimeError("UI checks require a Linux network namespace. Enable unprivileged user namespaces or passwordless sudo for unshare; isolation is never silently skipped.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path, help="Also render four genuine mobile UI screenshots into this directory")
    args = parser.parse_args()
    dotnet = os.environ.get("IT_DOTNET") or shutil.which("dotnet")
    if not dotnet:
        parser.error("Install the SDK from global.json, put dotnet on PATH, or set IT_DOTNET to its absolute path")
    dotnet = str(Path(dotnet).resolve())
    try:
        fence = network_fence()
    except RuntimeError as error:
        parser.exit(2, str(error) + "\n")
    output = HERE / "evidence" / datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True)
    env = os.environ.copy()
    env.update(DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    paths = [p for p in ROOT.rglob("*") if p.is_file()
             and not {".git", "bin", "obj", "evidence", "artifacts"}.intersection(p.relative_to(ROOT).parts)
             and (p.suffix in (".cs", ".axaml", ".csproj", ".props") or p.name in ("ui.json", "LICENSE.txt", "global.json"))]
    manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    source = {"commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "sha256": manifest}
    (output / "source.json").write_text(json.dumps(source, indent=2), encoding="utf-8")
    commands = []

    def run(name, command):
        with (output / (name + ".log")).open("w", encoding="utf-8") as log:
            try:
                result = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=300)
                code = result.returncode
            except (OSError, subprocess.TimeoutExpired) as error:
                log.write(str(error) + "\n")
                code = 1
        commands.append({"name": name, "argv": command, "exit_code": code})
        print(name, code, flush=True)
        return code

    exit_code = run("build", [dotnet, "build", str(HERE / "IT.UiChecks.csproj"), "-c", "Release", "--nologo"])
    if not exit_code:
        dll = HERE / "bin/Release/net8.0/IT.UiChecks.dll"
        for phase in ("fresh", "restore-en", "restore-zh"):
            code = run(phase, fence + [dotnet, str(dll), phase, str(output / "isolated-profile"), str(output / (phase + ".json"))])
            exit_code = exit_code or code
        if args.screenshots and not exit_code:
            exit_code = run("screenshots", fence + [dotnet, str(dll), "screenshots", str(output / "isolated-profile-screenshots"), str(args.screenshots.resolve())])
    reports = [json.loads(p.read_text(encoding="utf-8")) for p in output.glob("*.json")
               if p.name in ("fresh.json", "restore-en.json", "restore-zh.json")]
    unchanged = all((ROOT / path).is_file() and hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
                    for path, digest in manifest.items())
    exit_code = exit_code or (0 if unchanged and len(reports) == 3 else 2)
    summary = {"evidence": str(output), "source_commit": source["commit"], "commands": commands,
               "passed": sum(r["passed"] for r in reports), "failed": sum(r["failed"] for r in reports),
               "total": sum(r["total"] for r in reports), "processes": len(reports),
               "exit_code": exit_code, "source_unchanged": unchanged}
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
