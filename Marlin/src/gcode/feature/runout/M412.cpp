/**
 * Marlin 3D Printer Firmware
 * Copyright (c) 2020 MarlinFirmware [https://github.com/MarlinFirmware/Marlin]
 *
 * Based on Sprinter and grbl.
 * Copyright (c) 2011 Camiel Gubbels / Erik van der Zalm
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 *
 */

#include "../../../inc/MarlinConfig.h"

#if HAS_FILAMENT_SENSOR

#include "../../gcode.h"
#include "../../../feature/runout.h"

/**
 * M412: Enable / Disable filament runout detection
 *
 * Parameters
 *  R         : Reset the runout sensor
 *  S<bool>   : Reset and enable/disable the runout sensor
 *  H<bool>   : Enable/disable host handling of filament runout
 *  D<linear> : Extra distance to continue after runout is triggered
 *
 * With FILAMENT_SWITCH_AND_MOTION:
 *  L<linear> : Missing motion length to consider a jam
 */
void GcodeSuite::M412() {
  // ENC-R4 diagnostics: read-only GPIO snapshot for the S1 F401 runout input.
  #if MB(CREALITY_V24S1_301F4) && HAS_PROUI_RUNOUT_SENSOR
    if (parser.seen_test('V')) {
      static_assert(FIL_RUNOUT1_PIN == PC15, "ENC-R4 diagnostic expects PC15");
      const bool raw = READ(FIL_RUNOUT1_PIN);
      const bool active = PRO_data.Runout_active_state;
      const uint8_t mode = (GPIOC->MODER >> 30) & 3U;
      const uint8_t pull = (GPIOC->PUPDR >> 30) & 3U;
      SERIAL_ECHOLNPGM("ENC-R4 PC15 raw=", int(raw), " active=", int(active),
        " interpreted=", int(raw == active), " enabled=", int(runout.enabled),
        " mode=", mode, " pull=", pull);
      #if HAS_FILAMENT_RUNOUT_DISTANCE
        SERIAL_ECHOLNPGM("ENC-R4 monitor=", int(should_monitor_runout()),
          " latched=", int(runout.filament_ran_out),
          " motion=", int(PRO_data.FilamentMotionSensor),
          " distance=", runout.runout_distance(),
          " remaining=", runout.remaining_runout_mm(0),
          " pending=", int(runout.pending_runout_reset(0)));
      #endif
      return; // Never run reset/enable/distance/pin configuration setters here.
    }
  #endif
  if (parser.seen("RS"
    TERN_(HAS_FILAMENT_RUNOUT_DISTANCE, "D")
    TERN_(HOST_ACTION_COMMANDS, "H")
  )) {
    #if ENABLED(HOST_ACTION_COMMANDS)
      if (parser.seen('H')) runout.host_handling = parser.value_bool();
    #endif
    const bool seenR = parser.seen_test('R'), seenS = parser.seen('S');
    #if MB(CREALITY_V24S1_301F4) && HAS_FILAMENT_RUNOUT_DISTANCE
      // Read S before moving the parser to D; reset using the new distance.
      const bool enable = seenS && parser.value_bool();
      if (parser.seenval('D')) runout.set_runout_distance(parser.value_linear_units());
      if (seenR || seenS) runout.reset();
      if (seenS) runout.enabled = enable;
    #else
      if (seenR || seenS) runout.reset();
      if (seenS) runout.enabled = parser.value_bool();
      #if HAS_FILAMENT_RUNOUT_DISTANCE
        if (parser.seenval('D')) runout.set_runout_distance(parser.value_linear_units());
      #endif
    #endif
    #if ENABLED(FILAMENT_SWITCH_AND_MOTION)
      if (parser.seenval('L')) runout.set_motion_distance(parser.value_linear_units());
    #endif
  }
  else {
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Filament runout ", ON_OFF(runout.enabled));
    #if HAS_FILAMENT_RUNOUT_DISTANCE
      SERIAL_ECHOPGM(" ; Distance ", runout.runout_distance(), "mm");
    #endif
    #if ENABLED(FILAMENT_SWITCH_AND_MOTION)
      SERIAL_ECHOPGM(" ; Motion distance ", runout.motion_distance(), "mm");
    #endif
    #if ENABLED(HOST_ACTION_COMMANDS)
      SERIAL_ECHOPGM(" ; Host handling ", ON_OFF(runout.host_handling));
    #endif
    SERIAL_EOL();
  }
}

void GcodeSuite::M412_report(const bool forReplay/*=true*/) {
  TERN_(MARLIN_SMALL_BUILD, return);

  report_heading_etc(forReplay, F(STR_FILAMENT_RUNOUT_SENSOR));
  SERIAL_ECHOLNPGM(
    "  M412 S", runout.enabled
    #if HAS_FILAMENT_RUNOUT_DISTANCE
      , " D", LINEAR_UNIT(runout.runout_distance())
    #endif
    #if ENABLED(FILAMENT_SWITCH_AND_MOTION)
      , " L", LINEAR_UNIT(runout.motion_distance())
    #endif
    , " ; Sensor ", ON_OFF(runout.enabled)
  );
}

#endif // HAS_FILAMENT_SENSOR
