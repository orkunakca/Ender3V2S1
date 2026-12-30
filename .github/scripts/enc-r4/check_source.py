"""Fail closed if the scoped R4 correction changes unrelated firmware or calibration."""
from pathlib import Path
import subprocess, sys
root=Path(__file__).resolve().parents[3]
base=sys.argv[1]
assert base=="f4f30c3b18658c2c5871e5e2aee9dc257490a235"
allowed={
    "Marlin/src/feature/runout.h",
    "Marlin/src/gcode/feature/runout/M412.cpp",
    "Marlin/Version.h",
    ".github/scripts/enc-r4/test_runout.py",
    ".github/scripts/enc-r4/check_source.py",
    ".github/scripts/enc-r4/check_build.py",
    ".github/workflows/enc-r4-runout.yml"
}
paths=set(subprocess.check_output(["git","diff","--name-only",base,"HEAD"],cwd=root,text=True).splitlines())
assert paths==allowed, paths^allowed
def original(p): return subprocess.check_output(["git","show",f"{base}:{p}"],cwd=root).decode()
def current(p): return (root/p).read_text()
for p in ["Marlin/Configuration.h","Marlin/Configuration_adv.h","Marlin/src/module/settings.cpp","Marlin/src/lcd/dwin/common/encoder.cpp","Marlin/src/feature/runout.cpp","Marlin/src/MarlinCore.cpp"]:
    assert current(p)==original(p),p
assert '#define EEPROM_VERSION "R20"' in current("Marlin/src/module/settings.cpp")
h=current("Marlin/src/feature/runout.h")
c=current("Marlin/src/gcode/feature/runout/M412.cpp")
assert "response.rebase_runout_distance(mm)" in h
assert "mm_countdown.runout[i] += delta;" in h
assert "mm_countdown.runout[i] = runout_distance_mm;" in h
assert "mm_countdown.runout_reset.clear(i);" in h
assert "const bool enable = seenS && parser.value_bool();" in c
ordered=c[c.index("const bool enable = seenS"):c.index("    #else",c.index("const bool enable = seenS"))]
assert ordered.index("set_runout_distance") < ordered.index("runout.reset")
assert "ENC-R4 monitor=" in c and "ENC-R4 PC15 raw=" in c
assert current("Marlin/Version.h")==original("Marlin/Version.h").replace("ENC-R3","ENC-R4")
print("PASS: R3 base, scoped R4 correction, unchanged R20/thermal/encoder configurations")
