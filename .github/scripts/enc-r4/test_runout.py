"""Build the actual delayed-storage code extracted from the R3 and R4 sources.
Mocks are the one-extruder planner/ISR environment, not an alternative implementation.
"""
from pathlib import Path
import subprocess, tempfile, sys

ROOT = Path(__file__).resolve().parents[3]
BASE = "f4f30c3b18658c2c5871e5e2aee9dc257490a235"
FILE = "Marlin/src/feature/runout.h"
if len(sys.argv) > 1:
    old = Path(sys.argv[1]).read_text()
else:
    old = subprocess.check_output(["git", "show", f"{BASE}:{FILE}"], cwd=ROOT, text=True)
new = (ROOT / FILE).read_text()

STUB = r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#define MB(...) 1
#define ENABLED(...) 0
#define TERN_(...)
#define UNUSED(x) (void)(x)
#define NUM_RUNOUT_SENSORS 1
#define E_AXIS_N(e) (e)
static bool monitor = true, did_pause_print = false;
[[maybe_unused]] static bool irq_on = true;
#define CRITICAL_SECTION_START() const bool irqon = irq_on; irq_on = false
#define CRITICAL_SECTION_END() if (irqon) irq_on = true
static bool should_monitor_runout() { return monitor; }
template<int N> struct Flags {
  bool b = false;
  Flags(int v = 0): b(v) {}
  void set(int) { b = true; }
  void clear(int) { b = false; }
  bool operator[](int) const { return b; }
  explicit operator bool() const { return b; }
};
using runout_flags_t = Flags<1>;
struct block_t { struct { int32_t e; } steps; struct { bool e; } direction_bits; uint8_t extruder; };
static struct { float mm_per_step[1] = {0.01f}; } planner;
'''
TAIL = r'''
float RunoutResponseDelayed::runout_distance_mm = 200;
countdown_t RunoutResponseDelayed::mm_countdown;
using R = RunoutResponseDelayed;
static void feed(int steps, bool forward=true) {
  block_t b{{steps},{forward},0};
  R::block_completed(&b);
}
static bool out() { return bool(R::has_run_out()); }
'''
OLD_TEST = r'''
int main() {
  R::reset();
  // Actual old M412 order, including resetting before the new distance.
  R::reset();
  R::runout_distance_mm = 1;
  R::filament_present(0);  // previously present, then removed
  feed(50); feed(50); feed(50); feed(50);
  assert(!out());  // demonstrates the observed stale 200mm delay
  puts("R3 reproduction: >1mm extrusion, no runout due to stale 200mm");
}
'''
NEW_TEST = r'''
int main() {
  R::reset();
  assert(R::remaining_mm(0) == 200);
  // M412 S1 D1: new configured distance, then explicit reset.
  R::rebase_runout_distance(1);
  R::reset();
  assert(R::remaining_mm(0) == 1 && !R::reset_pending(0));
  R::filament_present(0);
  feed(50); feed(50); feed(50); feed(50);
  assert(out());
  // D0 with a real extrusion block, without re-triggering at idle.
  R::rebase_runout_distance(0); R::reset();
  assert(!out());
  monitor = false; feed(100); assert(!out());
  monitor = true; feed(10); assert(out());
  // Filament present repeatedly resets the countdown.
  R::rebase_runout_distance(1); R::reset();
  for (int j=0; j<20; j++) { feed(40); R::filament_present(0); assert(!out()); }
  // D-only / settings load preserves used distance, including retract debt.
  R::rebase_runout_distance(200); R::reset();
  feed(1000); R::rebase_runout_distance(20);
  assert(R::remaining_mm(0) == 10);
  feed(500, false); R::rebase_runout_distance(10);
  assert(R::remaining_mm(0) == 5);
  // Normal retract/unretract cancels and does not cause a false trigger.
  R::rebase_runout_distance(1); R::reset();
  feed(500,false); R::filament_present(0);
  assert(R::remaining_mm(0) == 6 && R::reset_pending(0));
  feed(500); assert(!out());
  R::filament_present(0); feed(30); R::filament_present(0); assert(!out());
  // Explicit reset removes stale deferred reset; IRQ state is preserved.
  R::reset(); assert(R::remaining_mm(0) == 1 && !R::reset_pending(0) && irq_on);
  irq_on=false; R::rebase_runout_distance(2); R::reset(); assert(!irq_on);
  puts("R4: immediate/1mm detection, present, idle, rebase, retract and IRQ tests PASS");
}
'''
def body(source):
    start=source.index("  typedef struct {\n    float runout[")
    end=source.index("#else // !HAS_FILAMENT_RUNOUT_DISTANCE", start)
    return source[start:end]
with tempfile.TemporaryDirectory() as t:
    for key, text, test in [("r3",old,OLD_TEST),("r4",new,NEW_TEST)]:
        p=Path(t)/f"{key}.cpp"
        p.write_text(STUB+body(text)+TAIL+test)
        exe=p.with_suffix("")
        subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
