#!/usr/bin/env python3
"""Align, release-sign and verify an APK without putting secrets in command arguments."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

from android_artifacts import find_build_tools, sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--sdk", default=os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT"))
    parser.add_argument("--keystore", default=os.environ.get("IT_KEYSTORE_PATH"))
    parser.add_argument("--alias", default=os.environ.get("IT_KEY_ALIAS", "it"))
    parser.add_argument("--password-env", default="IT_KEYSTORE_PASSWORD")
    args = parser.parse_args()
    if not args.input.is_file() or not args.input.stat().st_size:
        parser.error("APK missing")
    if not args.keystore or not Path(args.keystore).is_file():
        parser.error("Release keystore missing")
    if not os.environ.get(args.password_env):
        parser.error("Release signing password is not configured")
    if args.input.resolve() == args.output.resolve():
        parser.error("Signing output must differ from the input APK")
    try:
        tools = find_build_tools(args.sdk, "apksigner", "zipalign")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        # Sign/verify in an isolated temporary directory, then atomically publish the
        # verified APK. A failed signer must not leave a release-looking output.
        with tempfile.TemporaryDirectory(prefix="it-sign-", dir=args.output.parent) as directory:
            aligned = Path(directory) / "aligned.apk"
            signed = Path(directory) / "signed.apk"
            subprocess.run([str(tools / "zipalign"), "-P", "16", "-f", "4", str(args.input), str(aligned)], check=True)
            subprocess.run([str(tools / "apksigner"), "sign", "--ks", args.keystore, "--ks-key-alias", args.alias,
                            "--ks-pass", "env:" + args.password_env, "--key-pass", "env:" + args.password_env,
                            "--min-sdk-version", "23", "--v1-signing-enabled", "true", "--v2-signing-enabled", "true",
                            "--v3-signing-enabled", "true", "--v4-signing-enabled", "false", "--out", str(signed), str(aligned)], check=True)
            result = subprocess.run([str(tools / "apksigner"), "verify", "--min-sdk-version", "23", "--verbose", "--print-certs", str(signed)],
                                    text=True, capture_output=True, check=True)
            subprocess.run([str(tools / "zipalign"), "-c", "-P", "16", "4", str(signed)], check=True)
            signed.replace(args.output)
        args.output.with_suffix(".signing.txt").write_text(result.stdout + result.stderr, encoding="utf-8")
        digest = sha256(args.output)
        args.output.with_suffix(".apk.sha256").write_text(digest + "  " + args.output.name + "\n", encoding="utf-8")
        print(json.dumps({"apk": str(args.output), "bytes": args.output.stat().st_size, "sha256": digest,
                          "signature_verified": True, "zip_alignment_16k_verified": True}))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
