"""Estructuras de la memoria compartida de Assetto Corsa EVO.

Transcritas a ctypes desde la cabecera de dSyncro/acevo-shared-memory
(licencia MIT, (c) 2026 Domenico Mancini). Ver docs/CREDITOS.md.
Solo se declaran con nombre propio los campos necesarios para conservar los offsets.
"""
import ctypes as C

i8, u8, b, f, i32, u32, u64 = C.c_int8, C.c_uint8, C.c_bool, C.c_float, C.c_int32, C.c_uint32, C.c_uint64


class _S(C.Structure):
    _pack_ = 4
    _layout_ = "ms"


class Fisica(_S):
    _pack_ = 4
    _fields_ = [
        ("packetId", i32), ("gas", f), ("brake", f), ("fuel", f), ("gear", i32), ("rpms", i32),
        ("steerAngle", f), ("speedKmh", f), ("velocity", f * 3), ("accG", f * 3),
        ("wheelSlip", f * 4), ("wheelLoad", f * 4), ("wheelsPressure", f * 4),
        ("wheelAngularSpeed", f * 4), ("tyreWear", f * 4), ("tyreDirtyLevel", f * 4),
        ("tyreCoreTemperature", f * 4), ("camberRAD", f * 4), ("suspensionTravel", f * 4),
        ("drs", f), ("tc", f), ("heading", f), ("pitch", f), ("roll", f), ("cgHeight", f),
        ("carDamage", f * 5), ("numberOfTyresOut", i32), ("pitLimiterOn", i32), ("abs", f),
        ("kersCharge", f), ("kersInput", f), ("autoShifterOn", i32), ("rideHeight", f * 2),
        ("turboBoost", f), ("ballast", f), ("airDensity", f), ("airTemp", f), ("roadTemp", f),
        ("localAngularVel", f * 3), ("finalFF", f), ("performanceMeter", f),
        ("engineBrake", i32), ("ersRecoveryLevel", i32), ("ersPowerLevel", i32),
        ("ersHeatCharging", i32), ("ersIsCharging", i32), ("kersCurrentKJ", f),
        ("drsAvailable", i32), ("drsEnabled", i32), ("brakeTemp", f * 4), ("clutch", f),
        ("tyreTempI", f * 4), ("tyreTempM", f * 4), ("tyreTempO", f * 4),
        ("isAIControlled", i32), ("tyreContactPoint", (f * 3) * 4),
        ("tyreContactNormal", (f * 3) * 4), ("tyreContactHeading", (f * 3) * 4),
        ("brakeBias", f), ("localVelocity", f * 3), ("P2PActivations", i32), ("P2PStatus", i32),
        ("currentMaxRpm", i32), ("mz", f * 4), ("fx", f * 4), ("fy", f * 4),
        ("slipRatio", f * 4), ("slipAngle", f * 4), ("tcinAction", i32), ("absInAction", i32),
        ("suspensionDamage", f * 4), ("tyreTemp", f * 4), ("waterTemp", f), ("brakeTorque", f * 4),
        ("frontBrakeCompound", i32), ("rearBrakeCompound", i32), ("padLife", f * 4),
        ("discLife", f * 4), ("ignitionOn", i32), ("starterEngineOn", i32), ("isEngineRunning", i32),
        ("kerbVibration", f), ("slipVibrations", f), ("roadVibrations", f), ("absVibrations", f),
    ]


def _bloque(nombre, tam):
    """Subestructura de tamaño fijo que no necesitamos leer por dentro (alineada a 4)."""
    return type(nombre, (_S,), {"_pack_": 4, "_fields_": [("raw", u32 * (tam // 4))]})


Neumatico = _bloque("Neumatico", 256)
Danos = _bloque("Danos", 128)
Boxes = type("Boxes", (_S,), {"_pack_": 4, "_fields_": [("raw", C.c_char * 64)]})
Instrumentos = type("Instrumentos", (_S,), {"_pack_": 4, "_fields_": [("raw", C.c_char * 128)]})
Electronica = _bloque("Electronica", 128)
EstadoSesion = _bloque("EstadoSesion", 256)
Tiempos = _bloque("Tiempos", 256)
Ayudas = _bloque("Ayudas", 64)


class Graficos(_S):
    _pack_ = 4
    _fields_ = [
        ("packetId", i32), ("status", i32), ("focused_car_id", u64 * 2), ("player_car_id", u64 * 2),
        ("rpm", C.c_ushort), ("_flags", b * 16),
        ("display_speed_kmh", C.c_short), ("display_speed_mph", C.c_short), ("display_speed_ms", C.c_short),
        ("pitspeeding_delta", f), ("gear_int", C.c_short), ("rpm_percent", f), ("gas_percent", f),
        ("brake_percent", f), ("handbrake_percent", f), ("clutch_percent", f), ("steering_percent", f),
        ("ffb_strength", f), ("car_ffb_mult", f), ("water_temperature_percent", f),
        ("water_pressure_bar", f), ("fuel_pressure_bar", f), ("water_temperature_c", i8),
        ("air_temperature_c", i8), ("oil_temperature_c", f), ("oil_pressure_bar", f),
        ("exhaust_temperature_c", f), ("g_forces_x", f), ("g_forces_y", f), ("g_forces_z", f),
        ("turbo_boost", f), ("turbo_boost_level", f), ("turbo_boost_perc", f), ("steer_degrees", i32),
        ("current_km", f), ("total_km", u32), ("total_driving_time_s", u32), ("hora", i32),
        ("minuto", i32), ("segundo", i32), ("delta_time_ms", i32), ("current_lap_time_ms", i32),
        ("predicted_lap_time_ms", i32), ("fuel_litros", f), ("fuel_porcentaje", f),
        ("fuel_liter_per_km", f), ("km_per_fuel_liter", f), ("current_torque", f), ("current_bhp", i32),
        ("neumaticos", Neumatico * 4), ("npos", f), ("kers_charge_perc", f), ("kers_current_perc", f),
        ("control_lock_time", f), ("car_damage", Danos), ("car_location", i32), ("pit_info", Boxes),
        ("fuel_liter_used", f), ("fuel_liter_per_lap", f), ("laps_possible_with_fuel", f),
        ("battery_temperature", f), ("battery_voltage", f), ("inst_fuel_liter_per_km", f),
        ("inst_km_per_fuel_liter", f), ("gear_rpm_window", f), ("instrumentos", Instrumentos * 3),
        ("electronica", Electronica * 4), ("total_lap_count", i32), ("current_pos", u32),
        ("total_drivers", u32), ("last_laptime_ms", i32), ("best_laptime_ms", i32), ("flag", i32),
        ("global_flag", i32), ("max_gears", u32), ("engine_type", i32), ("has_kers", b),
        ("is_last_lap", b), ("performance_mode_name", C.c_char * 33), ("diff_coast_raw_value", f),
        ("diff_power_raw_value", f), ("race_cut_gained_time_ms", i32), ("distance_to_deadline", i32),
        ("race_cut_current_delta", f), ("session_state", EstadoSesion), ("timing_state", Tiempos),
        ("_red", i32 * 8), ("driver_name", C.c_char * 33), ("driver_surname", C.c_char * 33),
        ("car_model", C.c_char * 33), ("is_in_pit_box", b), ("is_in_pit_lane", b), ("is_valid_lap", b),
        ("car_coordinates", (f * 3) * 60), ("gap_ahead", f), ("gap_behind", f), ("active_cars", u8),
        ("fuel_per_lap", f), ("fuel_estimated_laps", f), ("ayudas", Ayudas), ("max_fuel", f),
        ("max_turbo_boost", f), ("use_single_compound", b), ("car_ids", (u64 * 2) * 60),
    ]


class Estatica(_S):
    _pack_ = 4
    _fields_ = [
        ("sm_version", C.c_char * 15), ("ac_evo_version", C.c_char * 15), ("session", i32),
        ("session_name", C.c_char * 33), ("event_id", u8), ("session_id", u8), ("starting_grip", i32),
        ("starting_ambient_c", f), ("starting_ground_c", f), ("is_static_weather", b),
        ("is_timed_race", b), ("is_online", b), ("number_of_sessions", i32), ("nation", C.c_char * 33),
        ("longitude", f), ("latitude", f), ("track", C.c_char * 33),
        ("track_configuration", C.c_char * 33), ("track_length_m", f),
    ]
