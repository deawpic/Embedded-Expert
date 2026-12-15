#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI-Native Electronic Circuit Engineering Calculator (`ee_calc.py`)
Provides deterministic physics & IPC standard calculations with structured JSON output:
- `divider`: Voltage divider + E24 nearest values + Worst-Case Tolerance (+/-1%, +/-5%)
- `trace`: IPC-2221 PCB trace width, resistance, voltage drop, and I^2*R dissipation
- `power`: LDO / Buck 40% current margin, thermal power dissipation P_d, and T_j rise
- `i2c`: UM10204 I2C bus pull-up resistor min/max sizing from bus capacitance (pF)
- `rc`: RC low-pass filter cutoff frequency f_c and 5-tau settling time
- `led`: LED / Optocoupler current-limiting resistor sizing & power rating check
"""

import argparse
import json
import math
import sys
from typing import Any, Dict, List

E24_SERIES: List[float] = [
    1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
    3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1,
]


def nearest_e24(target_ohm: float) -> float:
    if target_ohm <= 0:
        return 0.0
    decade = 10 ** math.floor(math.log10(target_ohm))
    norm = target_ohm / decade
    best = min(E24_SERIES, key=lambda x: abs(x - norm))
    if abs(10.0 - norm) < abs(best - norm):
        return round(10.0 * decade, 4)
    return round(best * decade, 4)


def calc_voltage_divider(
    vin: float,
    vout_target: float,
    r2_ohm: float = 10_000.0,
    tol_pct: float = 1.0,
    mcu_vmax: float = 3.3,
) -> Dict[str, Any]:
    if vout_target <= 0 or vout_target >= vin:
        raise ValueError("vout_target must be strictly between 0 and vin.")
    r1_ideal = r2_ohm * ((vin / vout_target) - 1.0)
    r1_std = nearest_e24(r1_ideal)
    r2_std = nearest_e24(r2_ohm)

    t = tol_pct / 100.0
    vout_nom = vin * (r2_std / (r1_std + r2_std))
    # Worst-case high: R1 at -tol, R2 at +tol
    r1_min, r2_max = r1_std * (1.0 - t), r2_std * (1.0 + t)
    vout_wc_max = vin * (r2_max / (r1_min + r2_max))
    # Worst-case low: R1 at +tol, R2 at -tol
    r1_max, r2_min = r1_std * (1.0 + t), r2_std * (1.0 - t)
    vout_wc_min = vin * (r2_min / (r1_max + r2_min))

    current_ma = (vin / (r1_std + r2_std)) * 1000.0
    power_r1_mw = ((vin - vout_nom) ** 2 / r1_std) * 1000.0
    thevenin_z_ohm = (r1_std * r2_std) / (r1_std + r2_std)

    return {
        "calculator": "voltage_divider",
        "vin_v": vin,
        "vout_target_v": vout_target,
        "r1_ideal_ohm": round(r1_ideal, 2),
        "r1_e24_ohm": r1_std,
        "r2_e24_ohm": r2_std,
        "tolerance_pct": tol_pct,
        "vout_nominal_v": round(vout_nom, 4),
        "vout_worst_case_min_v": round(vout_wc_min, 4),
        "vout_worst_case_max_v": round(vout_wc_max, 4),
        "divider_current_ma": round(current_ma, 4),
        "r1_power_mw": round(power_r1_mw, 3),
        "thevenin_impedance_ohm": round(thevenin_z_ohm, 2),
        "safe_for_mcu_gpio": vout_wc_max <= (mcu_vmax + 0.05),
        "adc_impedance_note": (
            "OK (<10k Ohm)" if thevenin_z_ohm <= 10_000 else "Add 100nF sampling cap or op-amp buffer (Z_th > 10k)"
        ),
    }


def calc_ipc2221_trace(
    current_a: float,
    temp_rise_c: float = 10.0,
    copper_oz: float = 1.0,
    length_mm: float = 50.0,
    internal_layer: bool = False,
) -> Dict[str, Any]:
    """IPC-2221 trace width: I = k * (dT^0.44) * (Area_mils2^0.725)"""
    k = 0.024 if internal_layer else 0.048
    area_mils2 = (current_a / (k * (temp_rise_c ** 0.44))) ** (1.0 / 0.725)
    thickness_mils = copper_oz * 1.378
    width_mils = area_mils2 / thickness_mils
    width_mm = width_mils * 0.0254

    # Copper resistivity at 25C ~ 1.724e-8 Ohm*m
    thickness_m = thickness_mils * 2.54e-5
    width_m = width_mm * 1e-3
    length_m = length_mm * 1e-3
    resistance_ohm = 1.724e-8 * (length_m / (width_m * thickness_m))
    vdrop_v = current_a * resistance_ohm
    ploss_mw = (current_a ** 2) * resistance_ohm * 1000.0

    return {
        "calculator": "ipc2221_trace_width",
        "standard": "IPC-2221",
        "layer": "internal" if internal_layer else "external",
        "current_a": current_a,
        "temp_rise_c": temp_rise_c,
        "copper_oz": copper_oz,
        "min_width_mm": round(width_mm, 3),
        "min_width_mils": round(width_mils, 2),
        "recommended_width_mm": round(max(0.25, width_mm * 1.25), 3),
        "trace_length_mm": length_mm,
        "trace_resistance_mohm": round(resistance_ohm * 1000.0, 3),
        "voltage_drop_mv": round(vdrop_v * 1000.0, 3),
        "power_loss_mw": round(ploss_mw, 3),
    }


def calc_ldo_thermal_and_margin(
    vin: float,
    vout: float,
    iload_a: float,
    ireg_max_a: float,
    r_theta_ja_c_per_w: float = 65.0,
    ambient_c: float = 40.0,
    tj_max_c: float = 125.0,
) -> Dict[str, Any]:
    pd_w = max(0.0, (vin - vout) * iload_a)
    tj_c = ambient_c + (pd_w * r_theta_ja_c_per_w)
    margin_pct = ((ireg_max_a - iload_a) / iload_a) * 100.0 if iload_a > 0 else 100.0

    return {
        "calculator": "ldo_power_thermal",
        "vin_v": vin,
        "vout_v": vout,
        "iload_a": iload_a,
        "regulator_max_a": ireg_max_a,
        "current_headroom_pct": round(margin_pct, 1),
        "passes_40pct_margin_gate": margin_pct >= 40.0 and iload_a <= ireg_max_a,
        "power_dissipation_w": round(pd_w, 3),
        "estimated_tj_c": round(tj_c, 1),
        "tj_max_c": tj_max_c,
        "thermal_safe": tj_c <= (tj_max_c - 15.0),
        "recommendation": (
            "LDO acceptable"
            if (tj_c <= (tj_max_c - 15.0) and pd_w < 1.0)
            else "Switch to Synchronous Buck Converter (excessive LDO heat dissipation!)"
        ),
    }


def calc_i2c_pullup(vcc: float = 3.3, cbus_pf: float = 120.0, speed_khz: int = 400) -> Dict[str, Any]:
    """Per NXP UM10204 I2C-bus specification: Rp_min = (Vcc - 0.4V)/3mA, Rp_max = tr / (0.8473 * Cb)"""
    tr_ns = 1000.0 if speed_khz <= 100 else (300.0 if speed_khz <= 400 else 120.0)
    iol_a = 0.020 if speed_khz > 400 else 0.003
    rp_min = (vcc - 0.4) / iol_a
    cb_f = cbus_pf * 1e-12
    tr_s = tr_ns * 1e-9
    rp_max = tr_s / (0.8473 * cb_f)
    rp_recommended = nearest_e24((rp_min + min(rp_max, 10_000.0)) / 2.0)

    return {
        "calculator": "i2c_pullup_um10204",
        "standard": "UM10204",
        "vcc_v": vcc,
        "bus_capacitance_pf": cbus_pf,
        "speed_khz": speed_khz,
        "rp_min_ohm": round(rp_min, 1),
        "rp_max_ohm": round(rp_max, 1),
        "recommended_e24_ohm": rp_recommended,
        "bus_valid": rp_max > rp_min,
    }


def calc_rc_filter(r_ohm: float, c_uf: float) -> Dict[str, Any]:
    c_f = c_uf * 1e-6
    tau_s = r_ohm * c_f
    fc_hz = 1.0 / (2.0 * math.pi * tau_s)
    return {
        "calculator": "rc_lowpass_filter",
        "r_ohm": r_ohm,
        "c_uf": c_uf,
        "cutoff_hz": round(fc_hz, 3),
        "tau_ms": round(tau_s * 1000.0, 4),
        "settling_5tau_ms": round(5.0 * tau_s * 1000.0, 4),
    }


def calc_led_resistor(vsupply: float, vf: float = 2.0, if_ma: float = 5.0) -> Dict[str, Any]:
    if vsupply <= vf:
        raise ValueError("Supply voltage must exceed LED/Optocoupler forward voltage Vf.")
    r_ideal = (vsupply - vf) / (if_ma / 1000.0)
    r_std = nearest_e24(r_ideal)
    i_actual_ma = ((vsupply - vf) / r_std) * 1000.0
    p_mw = ((vsupply - vf) ** 2 / r_std) * 1000.0
    pkg = "0603 (100mW)" if p_mw < 50 else ("0805 (125mW)" if p_mw < 75 else "1206 (250mW) or higher")
    return {
        "calculator": "led_optocoupler_resistor",
        "vsupply_v": vsupply,
        "vf_v": vf,
        "target_if_ma": if_ma,
        "r_ideal_ohm": round(r_ideal, 2),
        "r_e24_ohm": r_std,
        "actual_if_ma": round(i_actual_ma, 3),
        "resistor_power_mw": round(p_mw, 2),
        "recommended_package_2x_derated": pkg,
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="AI-Native Electronic Circuit Engineering Calculator")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("divider", help="Voltage divider & worst-case tolerance")
    d.add_argument("--vin", type=float, required=True)
    d.add_argument("--vout", type=float, required=True)
    d.add_argument("--r2", type=float, default=10000.0)
    d.add_argument("--tol", type=float, default=1.0)
    d.add_argument("--mcu-vmax", type=float, default=3.3)

    t = sub.add_parser("trace", help="IPC-2221 PCB trace width & voltage drop")
    t.add_argument("--current", type=float, required=True)
    t.add_argument("--dt", type=float, default=10.0)
    t.add_argument("--oz", type=float, default=1.0)
    t.add_argument("--length-mm", type=float, default=50.0)
    t.add_argument("--internal", action="store_true")

    pw = sub.add_parser("power", help="LDO thermal dissipation & 40% current margin check")
    pw.add_argument("--vin", type=float, required=True)
    pw.add_argument("--vout", type=float, required=True)
    pw.add_argument("--iload", type=float, required=True)
    pw.add_argument("--imax", type=float, required=True)
    pw.add_argument("--rtheta", type=float, default=65.0)
    pw.add_argument("--ambient", type=float, default=40.0)

    i2c = sub.add_parser("i2c", help="UM10204 I2C pull-up resistor min/max sizing")
    i2c.add_argument("--vcc", type=float, default=3.3)
    i2c.add_argument("--cbus-pf", type=float, default=120.0)
    i2c.add_argument("--speed-khz", type=int, default=400)

    rc = sub.add_parser("rc", help="RC low-pass filter cutoff & settling time")
    rc.add_argument("--r-ohm", type=float, required=True)
    rc.add_argument("--c-uf", type=float, required=True)

    led = sub.add_parser("led", help="LED / Optocoupler series resistor & package power derating")
    led.add_argument("--vsupply", type=float, required=True)
    led.add_argument("--vf", type=float, default=2.0)
    led.add_argument("--if-ma", type=float, default=5.0)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.cmd == "divider":
            res = calc_voltage_divider(args.vin, args.vout, args.r2, args.tol, args.mcu_vmax)
        elif args.cmd == "trace":
            res = calc_ipc2221_trace(args.current, args.dt, args.oz, args.length_mm, args.internal)
        elif args.cmd == "power":
            res = calc_ldo_thermal_and_margin(args.vin, args.vout, args.iload, args.imax, args.rtheta, args.ambient)
        elif args.cmd == "i2c":
            res = calc_i2c_pullup(args.vcc, args.cbus_pf, args.speed_khz)
        elif args.cmd == "rc":
            res = calc_rc_filter(args.r_ohm, args.c_uf)
        elif args.cmd == "led":
            res = calc_led_resistor(args.vsupply, args.vf, args.if_ma)
        else:
            return 2

        print(json.dumps(res, indent=2))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
