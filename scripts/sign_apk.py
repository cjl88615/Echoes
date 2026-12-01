#!/usr/bin/env python3
"""Align, release-sign and verify an APK without putting secrets in command arguments."""
import argparse, hashlib, json, os, pathlib, subprocess

def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',required=True,type=pathlib.Path); p.add_argument('--output',required=True,type=pathlib.Path); p.add_argument('--sdk',default=os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT')); p.add_argument('--keystore',default=os.environ.get('IT_KEYSTORE_PATH')); p.add_argument('--alias',default=os.environ.get('IT_KEY_ALIAS','it')); p.add_argument('--password-env',default='IT_KEYSTORE_PASSWORD'); a=p.parse_args()
    assert a.input.is_file() and a.input.stat().st_size>0, 'APK missing'
    assert a.sdk and a.keystore and pathlib.Path(a.keystore).is_file(), 'SDK/release keystore missing'
    assert os.environ.get(a.password_env), 'release signing password is not configured'
    tools=sorted((pathlib.Path(a.sdk)/'build-tools').glob('*'))
    tool=next(x for x in reversed(tools) if (x/'apksigner').exists() and (x/'zipalign').exists())
    a.output.parent.mkdir(parents=True,exist_ok=True); aligned=a.output.with_suffix('.aligned.apk')
    try:
        subprocess.run([str(tool/'zipalign'),'-p','-f','4',str(a.input),str(aligned)],check=True)
        subprocess.run([str(tool/'apksigner'),'sign','--ks',a.keystore,'--ks-key-alias',a.alias,'--ks-pass','env:'+a.password_env,'--key-pass','env:'+a.password_env,'--min-sdk-version','23','--v1-signing-enabled','true','--v2-signing-enabled','true','--v3-signing-enabled','true','--v4-signing-enabled','false','--out',str(a.output),str(aligned)],check=True)
        result=subprocess.run([str(tool/'apksigner'),'verify','--verbose','--print-certs',str(a.output)],text=True,capture_output=True,check=True)
        a.output.with_suffix('.signing.txt').write_text(result.stdout+result.stderr)
        sha=hashlib.sha256(a.output.read_bytes()).hexdigest(); a.output.with_suffix('.apk.sha256').write_text(sha+'  '+a.output.name+'\n')
        print(json.dumps({'apk':str(a.output),'bytes':a.output.stat().st_size,'sha256':sha,'signature_verified':True}))
    finally:
        aligned.unlink(missing_ok=True)
if __name__=='__main__': main()
