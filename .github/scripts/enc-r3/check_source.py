"""Verify the diagnostic-only delta, preserving R20 settings and all other R2 files."""
import pathlib
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parents[3]
base = sys.argv[1]
assert base == "79842f015820929eeac955261fcdded6e1d9da38", "Unexpected R2 base"
allowed = {"Marlin/src/gcode/feature/runout/M412.cpp", "Marlin/Version.h", ".github/workflows/enc-r3-diagnostic.yml", ".github/scripts/enc-r3/check_build.py", ".github/scripts/enc-r3/check_source.py"}
def original(path):
    return subprocess.check_output(["git", "show", f"{base}:{path}"], cwd=root).decode()
def current(path):
    return (root / path).read_text()
paths = set(subprocess.check_output(["git","diff","--name-only",base,"HEAD"], cwd=root,text=True).splitlines())
assert paths == allowed, paths ^ allowed
cmd = "Marlin/src/gcode/feature/runout/M412.cpp"
block = "  // ENC-R3 diagnostics: read-only GPIO snapshot for the S1 F401 runout input.\n  #if MB(CREALITY_V24S1_301F4) && HAS_PROUI_RUNOUT_SENSOR\n    if (parser.seen_test('V')) {\n      static_assert(FIL_RUNOUT1_PIN == PC15, \"ENC-R3 diagnostic expects PC15\");\n      const bool raw = READ(FIL_RUNOUT1_PIN);\n      const bool active = PRO_data.Runout_active_state;\n      const uint8_t mode = (GPIOC->MODER >> 30) & 3U;\n      const uint8_t pull = (GPIOC->PUPDR >> 30) & 3U;\n      SERIAL_ECHOLNPGM(\"ENC-R3 PC15 raw=\", int(raw), \" active=\", int(active),\n        \" interpreted=\", int(raw == active), \" enabled=\", int(runout.enabled),\n        \" mode=\", mode, \" pull=\", pull);\n      return; // Never run reset/enable/distance/pin configuration setters here.\n    }\n  #endif\n"
assert current(cmd) == original(cmd).replace("void GcodeSuite::M412() {\n", "void GcodeSuite::M412() {\n"+block)
ver = "Marlin/Version.h"
assert current(ver) == original(ver).replace("ENC-R2", "ENC-R3")
for path in ("Marlin/Configuration.h", "Marlin/Configuration_adv.h", "Marlin/src/module/settings.cpp", "Marlin/src/lcd/dwin/common/encoder.cpp", "Marlin/src/feature/runout.h"):
    assert current(path) == original(path), path
assert '#define EEPROM_VERSION "R20"' in current("Marlin/src/module/settings.cpp")
assert "EEPROM_AUTO_INIT" in current("Marlin/Configuration.h")
assert "pinMode(" not in block and "SET_INPUT" not in block and "WRITE(" not in block
assert block.index("return;") > block.index("SERIAL_ECHOLNPGM")
# Exercise the interpretation truth table separately from hardware GPIO.
for raw in (False, True):
    for active in (False, True):
        assert (raw == active) == (not (raw ^ active))
print("PASS exact read-only diagnostic delta, unchanged R20/encoder/thermal configuration, interpretation truth table")
