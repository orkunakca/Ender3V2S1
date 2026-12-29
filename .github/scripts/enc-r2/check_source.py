"""Require reviewed R2 source differences from the matched R1 configuration."""
import hashlib
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
BASE = sys.argv[1]
assert re.fullmatch(r"[0-9a-f]{40}", BASE)
def get(path):
    return subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT)
def local(path):
    return (ROOT / path).read_bytes()
def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

expected = {
    "Marlin/Configuration.h": "7cdc850edea1536a63e2db7eceb6e73348b466c6",
    "Marlin/Configuration_adv.h": "3b8b5b39374bb15769395fbac27e0cc114ab1225",
    "Marlin/Version.h": "1cd3dc38c757a55411264d381c3d595acd22b74c",
    "Marlin/src/module/settings.cpp": "c565638cd0af13bf19d2653e0bd47b3777b59e20",
}
baseline = {
    "Marlin/Configuration.h": "a2d6fcb3dac3bce1a34da7ae47f004033a79f77a",
    "Marlin/Configuration_adv.h": "9294713c345ef717fd75f8d397972c64c2fd2731",
    "Marlin/Version.h": "d47a19833f308cfc2306132003fb4b16337b633c",
    "platformio.ini": "423eb16b5967b08c7f3ef32c2efaf37edf488dc1",
    "Marlin/src/lcd/dwin/common/encoder.cpp": "94d72fcc2196669fcb05debf31e59cf0b82a894f",
}
for path, identity in baseline.items():
    assert blob(get(path)) == identity, f"Wrong R1 baseline: {path}"
for path, identity in expected.items():
    assert blob(local(path)) == identity, f"Unreviewed R2 bytes: {path}"
for path in ("platformio.ini", "Marlin/src/lcd/dwin/common/encoder.cpp"):
    assert local(path) == get(path), path
changed = set(subprocess.check_output(["git", "diff", "--name-only", BASE, "HEAD"], cwd=ROOT, text=True).splitlines())
allowed = set(expected) | {".github/workflows/enc-r2-build.yml", ".github/scripts/enc-r2/check_source.py",
                            ".github/scripts/enc-r2/check_build.py", ".github/scripts/enc-r2/test_encoder.py",
                            ".github/scripts/enc-r2/test_encoder.cpp"}
assert changed == allowed, f"Unexpected changed paths: {changed ^ allowed}"
print("PASS: exact reviewed source hashes, R1 identity, encoder intact, only permitted paths")
