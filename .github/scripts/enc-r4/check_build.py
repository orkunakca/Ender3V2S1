"""Fail-closed compile checks. Artifact is not hardware-approved."""
import hashlib
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys

log_path, package_path, output = map(pathlib.Path, sys.argv[1:])
build = pathlib.Path(".pio/build/STM32F401RC_creality")
bins, elfs = sorted(build.glob("*.bin")), sorted(build.glob("*.elf"))
assert len(bins) == len(elfs) == 1, (bins, elfs)
data = bins[0].read_bytes()
elf = elfs[0].read_bytes()
assert 8 < len(data) <= 196608, "Application flash overflow"
assert elf[:6] == b"\x7fELF\x01\x01" and struct.unpack_from("<H", elf, 18)[0] == 40, "Not ARM32 LE ELF"
entry = struct.unpack_from("<I", elf, 24)[0]
sp, reset = struct.unpack_from("<II", data)
assert 0x20000000 < sp <= 0x20010000, "Invalid initial stack pointer"
assert reset & 1 and 0x08010000 <= (reset & ~1) < 0x08040000, "Not F401RC bootloader-offset firmware"
assert 0x08010000 <= (entry & ~1) < 0x08040000, "ELF entry outside app flash"
sections = subprocess.check_output(["readelf", "-W", "-S", str(elfs[0])], text=True)
assert re.search(r"\.(?:isr_vector|vectors)\s+\S+\s+08010000\b", sections), "Vector table must be at 0x08010000"
raw_log = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", log_path.read_text())
usage = {}
for kind, limit in [("RAM", 65536), ("Flash", 196608)]:
    match = re.search(rf"{kind}:.*?used\s+(\d+)\s+bytes\s+from\s+(\d+)\s+bytes", raw_log)
    assert match, f"No verified {kind} measurement"
    used, total = map(int, match.groups())
    assert total == limit and 0 < used <= limit, (kind, used, total)
    usage[kind] = {"used": used, "limit": total}
pkgs = package_path.read_text()
assert re.search(r"ststm32\s+@\s+12\.1\.1(?:\s|$)", pkgs), "Wrong or unknown platform revision"
# Compile may optimize away debug type. Record UNKNOWN rather than invent measurement.
dwarf = subprocess.check_output(["readelf", "--debug-dump=info", str(elfs[0])], text=True, errors="replace")
size = None
for block in re.split(r"(?m)^\s*<\d+><[0-9a-f]+>:", dwarf):
    if "DW_TAG_structure_type" in block and re.search(r"DW_AT_name\s*:.*\bSettingsDataStruct\s*$", block, re.M):
        found = re.search(r"DW_AT_byte_size\s*:\s*(0x[0-9a-fA-F]+|\d+)", block)
        if found:
            size = int(found.group(1), 0)
            break
if size is not None:
    assert 100 + size + 11 <= 2048, "EEPROM serialized layout exceeds physical space"
assert b"ENC-R4" in data and b"ENC-R4 PC15 raw=" in data and b"ENC-R4 monitor=" in data, "Firmware diagnostic identification missing"
output.mkdir(parents=True, exist_ok=False)
name = output / "ENCR4-CANDIDATE-NOT-HARDWARE-TESTED.bin"
shutil.copy2(bins[0], name)
result = {
    "target": "STM32F401RC_creality", "bootloader_offset": "0x08010000",
    "bin_bytes": len(data), "bin_sha256": hashlib.sha256(data).hexdigest(),
    "usage": usage, "eeprom_settings_struct_bytes": size,
    "eeprom_status": "DWARF_ESTIMATE_NOT_RUNTIME_VERIFIED" if size is not None else "UNKNOWN",
    "hardware_status": "NOT_TESTED", "flash_authorization": False,
}
(output / "verification.json").write_text(json.dumps(result, indent=2) + "\n")
shutil.copy2(package_path, output / "packages.txt")
print(json.dumps(result, indent=2))
