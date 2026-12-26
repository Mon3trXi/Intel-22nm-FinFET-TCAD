#!/usr/bin/env python3
"""
Extract FinFET output (Id-Vd) metrics from Sentaurus DF-ISE .plt file(s).
Pure Python standard library; UTF-8 without BOM + Unix LF.
Usage:
  python3 extract_idvd.py [--weff 0.076] [--vd-lin 0.05] [--vd-sat 0.80] \
    [--sat-min 0.60] [--sat-max 0.80] [--idvg-sat <plt>] [--gm-sat <uS>] \
    <file1.plt> [file2.plt ...]
"""
import argparse
import math
import os
import re

DEFAULT_WEFF_UM = 0.076


def parse_plt_generic(filepath):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    m_ds = re.search(r"datasets\s*=\s*\[(.*?)\]", text, re.S)
    m_dt = re.search(r"Data\s*\{(.*?)\}", text, re.S)
    if not m_ds or not m_dt:
        raise ValueError(f"Invalid DF-ISE .plt format: {filepath}")

    cols = re.findall(r'"([^"]+)"', m_ds.group(1))
    nums = [float(x) for x in re.findall(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", m_dt.group(1))]
    ncol = len(cols)
    if ncol == 0 or len(nums) % ncol != 0:
        raise ValueError(f"Column count mismatch in {filepath}: {len(nums)} values vs {ncol} cols")

    idx_vg = cols.index("gate OuterVoltage")
    idx_vd = cols.index("drain OuterVoltage")
    idx_id = cols.index("drain TotalCurrent")

    rows = []
    for r in range(0, len(nums), ncol):
        rows.append((nums[r + idx_vg], nums[r + idx_vd], abs(nums[r + idx_id])))
    return rows


def parse_idvd(filepath):
    raw = parse_plt_generic(filepath)
    if not raw:
        return []
    vg0 = raw[0][0]
    clean = []
    for vg, vd, id_val in raw:
        # Stop at the start of any chained Load/gate-ramp segment appended after the Vds sweep
        if abs(vg - vg0) > 1e-6:
            break
        if clean and vd < clean[-1][1] - 1e-9:
            break
        if not clean or abs(vd - clean[-1][1]) > 1e-9:
            clean.append((vg, vd, id_val))
    return clean


def parse_idvg(filepath):
    raw = parse_plt_generic(filepath)
    clean = []
    for vg, vd, id_val in raw:
        if not clean or abs(vg - clean[-1][0]) > 1e-9:
            clean.append((vg, id_val, vd))
    return clean


def interp_linear(xs, ys, target):
    if len(xs) < 2:
        return float("nan")
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        if (x0 <= target <= x1) or (x1 <= target <= x0):
            if abs(x1 - x0) < 1e-15:
                return ys[i]
            t = (target - x0) / (x1 - x0)
            return ys[i] + t * (ys[i + 1] - ys[i])
    return float("nan")


def ols_slope(xs, ys):
    n = len(xs)
    if n < 2:
        return float("nan"), float("nan")
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return float("nan"), float("nan")
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    return slope, intercept


def extract_idvg_gm_info(filepath):
    data = parse_idvg(filepath)
    vgs = [p[0] for p in data]
    ids = [p[1] for p in data]
    n = len(vgs)
    gms = []
    for i in range(n):
        if i == 0:
            gm = (ids[1] - ids[0]) / (vgs[1] - vgs[0])
        elif i == n - 1:
            gm = (ids[-1] - ids[-2]) / (vgs[-1] - vgs[-2])
        else:
            gm = (ids[i + 1] - ids[i - 1]) / (vgs[i + 1] - vgs[i - 1])
        gms.append(gm)
    idx_max = max(range(n), key=lambda i: gms[i])
    return {
        "gm_peak": gms[idx_max],
        "vg_at_peak": vgs[idx_max],
        "gm_end": gms[-1],
        "vg_end": vgs[-1],
        "id_end": ids[-1],
        "vd_end": data[-1][2],
    }


def extract_metrics(filepath, weff_um=DEFAULT_WEFF_UM, vd_lin=0.05, vd_sat=0.80,
                    sat_min=0.60, sat_max=0.80):
    data = parse_idvd(filepath)
    if len(data) < 2:
        raise ValueError(f"Too few data points ({len(data)}) in {filepath}")

    vgs_val = data[0][0]
    vds = [p[1] for p in data]
    ids = [p[2] for p in data]

    id_lin = interp_linear(vds, ids, vd_lin)
    if not math.isnan(id_lin) and id_lin > 0:
        r_on_ohm = vd_lin / id_lin
        r_on_kohm = r_on_ohm / 1e3
        r_on_ohm_um = r_on_ohm * weff_um
    else:
        r_on_kohm = float("nan")
        r_on_ohm_um = float("nan")

    id_sat = interp_linear(vds, ids, vd_sat)
    if math.isnan(id_sat) and abs(vds[-1] - vd_sat) < 1e-3:
        id_sat = ids[-1]
    id_sat_uA = id_sat * 1e6 if not math.isnan(id_sat) else float("nan")
    id_sat_mA_um = (id_sat / weff_um) * 1e3 if not math.isnan(id_sat) else float("nan")

    sat_pts = [(v, i) for v, i in zip(vds, ids) if sat_min - 1e-9 <= v <= sat_max + 1e-9]
    if len(sat_pts) >= 2:
        g_ds, _ = ols_slope([p[0] for p in sat_pts], [p[1] for p in sat_pts])
    else:
        g_ds = float("nan")

    if not math.isnan(g_ds) and g_ds > 0:
        r_o_kohm = (1.0 / g_ds) / 1e3
        r_o_kohm_um = r_o_kohm * weff_um
    else:
        r_o_kohm = float("nan")
        r_o_kohm_um = float("nan")

    return {
        "name": os.path.basename(filepath),
        "Vgs": vgs_val,
        "Vds_max": vds[-1],
        "npts": len(data),
        "R_on_kohm": r_on_kohm,
        "R_on_ohm_um": r_on_ohm_um,
        "Id_sat_uA": id_sat_uA,
        "Id_sat_mA_um": id_sat_mA_um,
        "g_ds_uS": g_ds * 1e6 if not math.isnan(g_ds) else float("nan"),
        "g_ds_uS_um": (g_ds / weff_um) * 1e6 if not math.isnan(g_ds) else float("nan"),
        "r_o_kohm": r_o_kohm,
        "r_o_kohm_um": r_o_kohm_um,
        "sat_npts": len(sat_pts),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Extract FinFET Id-Vd metrics from Sentaurus DF-ISE .plt files."
    )
    parser.add_argument("--weff", type=float, default=DEFAULT_WEFF_UM, help="Effective width Weff in um")
    parser.add_argument("--vd-lin", type=float, default=0.05, help="Linear Vds point for R_on (V)")
    parser.add_argument("--vd-sat", type=float, default=0.80, help="Saturation Vds point for Id,sat (V)")
    parser.add_argument("--sat-min", type=float, default=0.60, help="Lower Vds bound for g_ds OLS fit (V)")
    parser.add_argument("--sat-max", type=float, default=0.80, help="Upper Vds bound for g_ds OLS fit (V)")
    parser.add_argument("--idvg-sat", type=str, default=None, help="Optional IdVg saturation .plt for A_v")
    parser.add_argument("--gm-sat", type=float, default=None, help="Optional peak gm_sat in uS for A_v")
    parser.add_argument("files", nargs="+", help="One or more Id-Vd DF-ISE .plt files")
    args = parser.parse_args()

    results = [
        extract_metrics(p, args.weff, args.vd_lin, args.vd_sat, args.sat_min, args.sat_max)
        for p in args.files
    ]

    headers = ["Metric", "Unit"] + [r["name"] for r in results]
    rows = [
        ("Gate Bias Vgs", "V", [f"{r['Vgs']:.3f}" for r in results]),
        ("Points / Max Vds", "-", [f"{r['npts']} / {r['Vds_max']:.3f}V" for r in results]),
        (f"R_on (@Vds={args.vd_lin:.2f}V)", "kOhm/fin", [f"{r['R_on_kohm']:.3f}" for r in results]),
        (f"R_on * Weff (@Vds={args.vd_lin:.2f}V)", "Ohm*um", [f"{r['R_on_ohm_um']:.1f}" for r in results]),
        (f"Id,sat (@Vds={args.vd_sat:.2f}V)", "uA/fin", [f"{r['Id_sat_uA']:.3f}" for r in results]),
        (f"Id,sat / Weff (@Vds={args.vd_sat:.2f}V)", "mA/um", [f"{r['Id_sat_mA_um']:.4f}" for r in results]),
        (f"g_ds (fit [{args.sat_min:.2f},{args.sat_max:.2f}]V)", "uS/fin", [f"{r['g_ds_uS']:.3f}" for r in results]),
        (f"g_ds / Weff (fit npts)", "uS/um", [f"{r['g_ds_uS_um']:.1f} ({r['sat_npts']})" for r in results]),
        ("r_o = 1 / g_ds", "kOhm/fin", [f"{r['r_o_kohm']:.3f}" for r in results]),
        ("r_o * Weff", "kOhm*um", [f"{r['r_o_kohm_um']:.4f}" for r in results]),
    ]

    print(f"Normalization: Weff = {args.weff:.4f} um")
    table = [[m, u] + vals for m, u, vals in rows]
    widths = [max(len(h), max(len(r[i]) for r in table)) for i, h in enumerate(headers)]
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    print(sep)
    print("| " + " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers)) + " |")
    print(sep)
    for m, u, vals in rows:
        line = [m, u] + vals
        print("| " + " | ".join(line[i].ljust(widths[i]) for i in range(len(headers))) + " |")
    print(sep)

    # Find highest-Vgs curve (closest to 0.80 V) for intrinsic gain & cross-check
    r_top = max(results, key=lambda r: r["Vgs"])
    g_ds_top = r_top["g_ds_uS"] * 1e-6 if not math.isnan(r_top["g_ds_uS"]) else float("nan")

    if args.gm_sat is not None and not math.isnan(g_ds_top) and g_ds_top > 0:
        gm_s = args.gm_sat * 1e-6
        print(f"Intrinsic Gain A_v (gm_sat={args.gm_sat:.2f} uS / g_ds={r_top['g_ds_uS']:.3f} uS, {r_top['name']}): {gm_s / g_ds_top:.2f}")

    if args.idvg_sat is not None:
        info = extract_idvg_gm_info(args.idvg_sat)
        if not math.isnan(g_ds_top) and g_ds_top > 0:
            av_peak = info["gm_peak"] / g_ds_top
            av_end = info["gm_end"] / g_ds_top
            print(
                f"Intrinsic Gain A_v ({r_top['name']} vs {os.path.basename(args.idvg_sat)}): "
                f"A_v(peak gm={info['gm_peak']*1e6:.2f} uS @ Vg={info['vg_at_peak']:.3f}V) = {av_peak:.2f}; "
                f"A_v(gm={info['gm_end']*1e6:.2f} uS @ Vg={info['vg_end']:.3f}V) = {av_end:.2f}"
            )
        id_idvd_mA_um = r_top["Id_sat_mA_um"]
        id_idvg_mA_um = (info["id_end"] / args.weff) * 1e3
        rel_err = abs(id_idvd_mA_um - id_idvg_mA_um) / id_idvg_mA_um * 100.0 if id_idvg_mA_um > 0 else float("nan")
        print(
            f"Cross-Check (Vg={r_top['Vgs']:.3f}V, Vd={args.vd_sat:.3f}V): "
            f"IdVd={id_idvd_mA_um:.6f} mA/um vs IdVg_VdSat={id_idvg_mA_um:.6f} mA/um | "
            f"RelErr = {rel_err:.4f}%"
        )


if __name__ == "__main__":
    main()
