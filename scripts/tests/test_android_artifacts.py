"""Packaging regressions: reject APKs for the wrong product/version/architecture."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from android_artifacts import find_build_tools, parse_badging, project_metadata, validate_metadata

BADGING = """package: name='com.cjl88615.it' versionCode='2' versionName='1.0.1' platformBuildVersionName='16'
sdkVersion:'23'
targetSdkVersion:'36'
uses-permission: name='android.permission.INTERNET'
uses-permission: name='android.permission.INTERNET'
uses-permission: name='android.permission.FOREGROUND_SERVICE'
application-label:'IT'
application-label-zh:'IT'
application: label='IT' icon='res/drawable/it_icon.xml'
native-code: 'armeabi-v7a' 'arm64-v8a'
"""
EXPECTED = {
    "package_id": "com.cjl88615.it", "application_label": "IT",
    "version_code": "2", "version_name": "1.0.1",
    "min_sdk": "23", "target_sdk": "36", "abis": ["arm64-v8a", "armeabi-v7a"],
}

# Captured shape from aapt2 37.0.0 linking a synthetic manifest with a literal
# application label. It reports minSdkVersion and no application-label record.
MODERN_BADGING = """package: name='com.cjl88615.it' versionCode='2' versionName='1.0.1' platformBuildVersionName='16' platformBuildVersionCode='36' compileSdkVersion='36' compileSdkVersionCodename='16'
minSdkVersion:'23'
targetSdkVersion:'36'
uses-permission: name='android.permission.INTERNET'
application: label='IT' icon=''
native-code: 'arm64-v8a' 'armeabi-v7a'
"""


class ApkMetadataTests(unittest.TestCase):
    def test_accepts_matching_universal_apk_independent_of_abi_order(self):
        actual = parse_badging(BADGING)
        validate_metadata(actual, EXPECTED)
        self.assertEqual(actual["permissions"], ["android.permission.FOREGROUND_SERVICE", "android.permission.INTERNET"])

    def test_accepts_current_aapt2_min_sdk_and_literal_application_label(self):
        validate_metadata(parse_badging(MODERN_BADGING), EXPECTED)

    def test_rejects_wrong_product_or_stale_version_or_missing_architecture(self):
        invalid = {"package_id": "com.sinaxhpm.echoes", "application_label": "Echoes", "version_code": "1",
                   "version_name": "1.0.0", "min_sdk": "24", "target_sdk": "34", "abis": ["arm64-v8a"]}
        for key, value in invalid.items():
            with self.subTest(field=key):
                actual = copy.deepcopy(EXPECTED)
                actual[key] = value
                with self.assertRaisesRegex(ValueError, key):
                    validate_metadata(actual, EXPECTED)

    def test_rejects_badging_without_required_fields(self):
        no_label = BADGING.replace("application-label:'IT'", "").replace("application: label='IT' icon='res/drawable/it_icon.xml'", "")
        for text in ("", BADGING.replace("sdkVersion:'23'", ""), no_label,
                     MODERN_BADGING.replace("minSdkVersion:'23'", ""),
                     MODERN_BADGING.replace("application: label='IT' icon=''", "")):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_badging(text)

    def test_missing_native_code_fails_universal_apk_contract(self):
        actual = parse_badging(BADGING.replace("native-code: 'armeabi-v7a' 'arm64-v8a'", ""))
        with self.assertRaisesRegex(ValueError, "abis"):
            validate_metadata(actual, EXPECTED)

    def test_current_project_uses_safe_dynamic_filename_and_expected_abis(self):
        actual = project_metadata()
        self.assertRegex(actual["version_name"], r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
        self.assertEqual(actual["package_id"], "com.cjl88615.it")
        self.assertEqual(actual["abis"], ["arm64-v8a", "armeabi-v7a"])


class BuildToolsTests(unittest.TestCase):
    def test_numeric_order_ignores_previews_and_incomplete_installs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for version in ("9.0.0", "35.0.0", "36.0.0", "37.0.0-rc1", "38.0.0"):
                tools = root / "build-tools" / version
                tools.mkdir(parents=True)
                (tools / "apksigner").touch()
                if version != "38.0.0":
                    (tools / "zipalign").touch()
            self.assertEqual(find_build_tools(root, "apksigner", "zipalign").name, "36.0.0")

    def test_missing_sdk_or_tools_reports_actionable_failure(self):
        with self.assertRaisesRegex(ValueError, "ANDROID_HOME"):
            find_build_tools(None, "apksigner")
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "apksigner"):
                find_build_tools(directory, "apksigner")


if __name__ == "__main__":
    unittest.main()
