#!/usr/bin/env python3
"""
Extract FinFET AC small-signal metrics (C-V, parasitic ratio, tau_CV/I, tau_Q,
EDP, f_T, and Kirchhoff conservation / DC-AC cross-checks) from Sentaurus
DF-ISE Mixed-Mode AC .plt files. Pure Python standard library, UTF-8 LF.

Usage (single configuration):
  python extract_ac.py --weff 0.076 --vdd 0.8 \
      --cv-lin ac_cv_lin_n1101_ac_des.plt \
      --cv-sat ac_cv_sat_n1101_ac_des.plt \
      --ft-sat ac_ft_sat_n1101_ac_des.plt \
      [--ion 6.541e-5 | --idvg-sat IdVg_VdSat_wf433_des.plt] \
      [--idvg-lin IdVg_VdLin_wf433_des.plt] \
      [--label "34nm/88deg"]

Usage (batch CSV + summary table via JSON manifest):
  python extract_ac.py --manifest manifest.json [--csv out.csv]
"""
import argparse
import csv
import json
import math
import os
import re
import sys


def parse_ac_plt(filepath):
    """Parse Sentaurus DF-ISE AC .plt file into (cols, list_of_row_dicts)."""
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    m_ds = re.search(r"datasets\s*=\s*\[(.*?)\]", text, re.S)
    m_dt = re.search(r"Data\s*\{(.*?)\}", text, re.S)
    if not m_ds or not m_dt:
        raise ValueError(f"Invalid DF-ISE AC .plt format: {filepath}")

    cols = re.findall(r'"([^"]+)"', m_ds.group(1))
    nums = [
        float(x)
        for x in re.findall(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", m_dt.group(1))
    ]
    ncol = len(cols)
    if ncol == 0 or len(nums) % ncol != 0:
        raise ValueError(
            f"Column count mismatch in {filepath}: {len(nums)} values vs {ncol} cols"
        )

    rows = []
    for r in range(0, len(nums), ncol):
        row = {cols[c]: nums[r + c] for c in range(ncol)}
        rows.append(row)
    return cols, rows


def parse_dc_idvg_plt(filepath):
    """Parse DC Id-Vg .plt file and return deduplicated (vg, id_abs, vd) list."""
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    m_ds = re.search(r"datasets\s*=\s*\[(.*?)\]", text, re.S)
    m_dt = re.search(r"Data\s*\{(.*?)\}", text, re.S)
    if not m_ds or not m_dt:
        raise ValueError(f"Invalid DF-ISE DC .plt format: {filepath}")

    cols = re.findall(r'"([^"]+)"', m_ds.group(1))
    nums = [
        float(x)
        for x in re.findall(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", m_dt.group(1))
    ]
    ncol = len(cols)
    idx_vg = cols.index("gate OuterVoltage")
    idx_id = cols.index("drain TotalCurrent")
    idx_vd = cols.index("drain OuterVoltage")

    clean = []
    for r in range(0, len(nums), ncol):
        vg = nums[r + idx_vg]
        id_val = abs(nums[r + idx_id])
        vd = nums[r + idx_vd]
        if not clean or abs(vg - clean[-1][0]) > 1e-9:
            clean.append((vg, id_val, vd))
    return clean


def eval_iso_ioff_ion(dc_rows, weff_um, target_nA_um=10.0):
    """Evaluate iso-Ioff saturation current (A/fin) at target_nA_um."""
    vgs = [r[0] for r in dc_rows]
    ids = [r[1] for r in dc_rows]
    i_target = target_nA_um * 1e-9 * weff_um
    vdd = vgs[-1] - vgs[0]
    n = len(vgs)
    vg_off = float("nan")

    for i in range(n - 1):
        if ids[i] > 0 and ids[i + 1] > 0 and (
            (ids[i] <= i_target <= ids[i + 1]) or (ids[i + 1] <= i_target <= ids[i])
        ):
            ly0, ly1 = math.log10(ids[i]), math.log10(ids[i + 1])
            if abs(ly1 - ly0) > 1e-15:
                vg_off = vgs[i] + (math.log10(i_target) - ly0) / (ly1 - ly0) * (
                    vgs[i + 1] - vgs[i]
                )
                break

    if math.isnan(vg_off):
        if i_target < ids[0] and ids[0] > 0 and ids[1] > ids[0]:
            slope = (math.log10(ids[1]) - math.log10(ids[0])) / (vgs[1] - vgs[0])
            if slope > 0:
                vg_off = vgs[0] + (math.log10(i_target) - math.log10(ids[0])) / slope

    if math.isnan(vg_off):
        return float("nan")

    vg_on = vg_off + vdd
    if vgs[0] <= vg_on <= vgs[-1]:
        for i in range(n - 1):
            if vgs[i] <= vg_on <= vgs[i + 1]:
                t = (vg_on - vgs[i]) / (vgs[i + 1] - vgs[i])
                return ids[i] + t * (ids[i + 1] - ids[i])
    elif vg_on > vgs[-1] and (vg_on - vgs[-1]) <= 0.25 and n >= 2:
        slope = (ids[-1] - ids[-2]) / (vgs[-1] - vgs[-2])
        return ids[-1] + slope * (vg_on - vgs[-1])
    return float("nan")


def get_dc_end_gm(dc_rows):
    """Estimate differential gm = dId/dVg at the final Vg=Vdd point (S/fin)."""
    if len(dc_rows) < 2:
        return float("nan")
    vg1, id1, _ = dc_rows[-2]
    vg2, id2, _ = dc_rows[-1]
    if abs(vg2 - vg1) < 1e-12:
        return float("nan")
    return (id2 - id1) / (vg2 - vg1)


def detect_port_names(cols):
    """Detect port labels (g/d/s/b vs gate/drain/source/substrate)."""
    if "c(g,g)" in cols:
        return "g", "d", "s", "b"
    if "c(gate,gate)" in cols:
        return "gate", "drain", "source", "substrate"
    raise ValueError(f"Unrecognized gate capacitance column in {cols[:10]}")


def check_conservation(rows, g, d, s, b):
    """Return max relative Kirchhoff capacitance conservation error (%)."""
    max_err = 0.0
    for row in rows:
        cgg = row[f"c({g},{g})"]
        cgd = row[f"c({g},{d})"]
        cgs = row[f"c({g},{s})"]
        cgb = row[f"c({g},{b})"]
        if abs(cgg) > 1e-24:
            err = abs(cgg + cgd + cgs + cgb) / abs(cgg) * 100.0
            if err > max_err:
                max_err = err
    return max_err


def compute_h21_and_ft(ft_rows, g, d):
    """
    Compute |h21(f)| = |Y_dg(f) / Y_gg(f)| where Y = A + j * 2*pi*f * C.
    Extract f_T (Hz) via log-log interpolation at |h21| = 1 (0 dB),
    plus slope (dB/dec) near the 0 dB crossing.
    """
    freqs = []
    h21_mag = []
    h21_db = []
    for row in ft_rows:
        f = row["frequency"]
        if f <= 0:
            continue
        w = 2.0 * math.pi * f
        ydg = complex(row[f"a({d},{g})"], w * row[f"c({d},{g})"])
        ygg = complex(row[f"a({g},{g})"], w * row[f"c({g},{g})"])
        if abs(ygg) < 1e-30:
            continue
        h = abs(ydg / ygg)
        freqs.append(f)
        h21_mag.append(h)
        h21_db.append(20.0 * math.log10(max(h, 1e-30)))

    ft_hz = float("nan")
    slope_db_dec = float("nan")
    for i in range(len(freqs) - 1):
        if h21_db[i] >= 0.0 >= h21_db[i + 1]:
            lf0, lf1 = math.log10(freqs[i]), math.log10(freqs[i + 1])
            d0, d1 = h21_db[i], h21_db[i + 1]
            if abs(d1 - d0) > 1e-12:
                lf_cross = lf0 + (0.0 - d0) / (d1 - d0) * (lf1 - lf0)
                ft_hz = 10.0 ** lf_cross
                slope_db_dec = (d1 - d0) / (lf1 - lf0)
            break

    # Fallback: -20 dB/dec extrapolation from lowest-frequency well-behaved point
    if math.isnan(ft_hz) and len(freqs) >= 2:
        # Use point around 10 GHz if available
        idx = min(len(freqs) - 1, max(0, len(freqs) // 3))
        ft_hz = freqs[idx] * h21_mag[idx]
        if idx + 1 < len(freqs):
            slope_db_dec = (h21_db[idx + 1] - h21_db[idx]) / (
                math.log10(freqs[idx + 1]) - math.log10(freqs[idx])
            )

    return ft_hz, slope_db_dec, freqs, h21_db


def extract_single(
    cv_lin_path,
    cv_sat_path,
    ft_sat_path,
    weff_um,
    vdd=0.8,
    ion_a=None,
    ion_iso_a=None,
    idvg_sat_path=None,
    idvg_lin_path=None,
    label="",
):
    cols_lin, rows_lin = parse_ac_plt(cv_lin_path)
    cols_sat, rows_sat = parse_ac_plt(cv_sat_path)
    cols_ft, rows_ft = parse_ac_plt(ft_sat_path)

    g, d, s, b = detect_port_names(cols_lin)

    # Sort by Vg ascending
    rows_lin.sort(key=lambda r: r[f"v({g})"])
    rows_sat.sort(key=lambda r: r[f"v({g})"])
    rows_ft.sort(key=lambda r: r["frequency"])

    cons_err_lin = check_conservation(rows_lin, g, d, s, b)
    cons_err_sat = check_conservation(rows_sat, g, d, s, b)

    # Zero-bias parasitic capacitance (Vg=0, Vd=0.05)
    r_zero = rows_lin[0]
    c_para = r_zero[f"c({g},{g})"]  # F/fin

    # Linear ON capacitance (Vg=Vdd, Vd=0.05)
    r_lin_on = rows_lin[-1]
    cgg_lin_on = r_lin_on[f"c({g},{g})"]

    # Saturation ON capacitance (Vg=Vdd, Vd=Vdd)
    r_sat_on = rows_sat[-1]
    cgg_sat_on = r_sat_on[f"c({g},{g})"]
    cgs_sat_on = -r_sat_on[f"c({g},{s})"]
    cgd_sat_on = -r_sat_on[f"c({g},{d})"]
    cgb_sat_on = -r_sat_on[f"c({g},{b})"]
    gm_ac_sat_on = r_sat_on[f"a({d},{g})"]  # S/fin

    # Peak AC gm in linear & saturation
    gm_ac_lin_max = max(r[f"a({d},{g})"] for r in rows_lin)
    gm_ac_sat_max = max(r[f"a({d},{g})"] for r in rows_sat)

    c_int = cgg_sat_on - c_para
    para_ratio_pct = (c_para / cgg_sat_on) * 100.0 if cgg_sat_on > 0 else float("nan")
    miller_ratio_pct = (cgd_sat_on / cgg_sat_on) * 100.0 if cgg_sat_on > 0 else float("nan")

    # Trapezoidal charge integral Q_g = integral_0^Vdd C_gg,sat(Vg) dVg
    q_int = 0.0
    for i in range(len(rows_sat) - 1):
        v0, v1 = rows_sat[i][f"v({g})"], rows_sat[i + 1][f"v({g})"]
        c0, c1 = rows_sat[i][f"c({g},{g})"], rows_sat[i + 1][f"c({g},{g})"]
        q_int += 0.5 * (c0 + c1) * (v1 - v0)

    # DC cross-check and Ion extraction
    gm_dc_sat_on = float("nan")
    if idvg_sat_path and os.path.isfile(idvg_sat_path):
        dc_sat = parse_dc_idvg_plt(idvg_sat_path)
        if ion_a is None:
            ion_a = dc_sat[-1][1]
        if ion_iso_a is None:
            ion_iso_a = eval_iso_ioff_ion(dc_sat, weff_um, target_nA_um=10.0)
        gm_dc_sat_on = get_dc_end_gm(dc_sat)

    gm_dc_ac_diff_pct = float("nan")
    if not math.isnan(gm_dc_sat_on) and abs(gm_dc_sat_on) > 1e-12:
        gm_dc_ac_diff_pct = (gm_ac_sat_on - gm_dc_sat_on) / gm_dc_sat_on * 100.0

    # Delay, Energy, EDP
    if ion_a and ion_a > 0:
        tau_cvi_ps = (cgg_sat_on * vdd / ion_a) * 1e12
        tau_q_ps = (q_int / ion_a) * 1e12
    else:
        tau_cvi_ps = float("nan")
        tau_q_ps = float("nan")

    if ion_iso_a and ion_iso_a > 0:
        tau_q_iso_ps = (q_int / ion_iso_a) * 1e12
        tau_cvi_iso_ps = (cgg_sat_on * vdd / ion_iso_a) * 1e12
    else:
        tau_q_iso_ps = float("nan")
        tau_cvi_iso_ps = float("nan")

    e_dyn_aj = 0.5 * cgg_sat_on * (vdd ** 2) * 1e18  # aJ/fin
    e_dyn_fj_um = (e_dyn_aj * 1e-3) / weff_um  # fJ/um
    edp_cvi_aj_ps = e_dyn_aj * tau_cvi_ps
    edp_q_aj_ps = e_dyn_aj * tau_q_ps

    # f_T from |h21|=1 and quasi-static estimate
    ft_hz, h21_slope, _, _ = compute_h21_and_ft(rows_ft, g, d)
    ft_ghz = ft_hz * 1e-9
    ft_qs_ghz = (gm_ac_sat_on / (2.0 * math.pi * cgg_sat_on)) * 1e-9 if cgg_sat_on > 0 else float("nan")

    return {
        "label": label or os.path.basename(cv_sat_path),
        "weff_um": weff_um,
        "vdd_v": vdd,
        "npts_lin": len(rows_lin),
        "npts_sat": len(rows_sat),
        "npts_ft": len(rows_ft),
        "cons_err_lin_pct": cons_err_lin,
        "cons_err_sat_pct": cons_err_sat,
        "c_para_aF": c_para * 1e18,
        "c_para_fF_um": (c_para * 1e15) / weff_um,
        "cgg_lin_on_aF": cgg_lin_on * 1e18,
        "cgg_lin_on_fF_um": (cgg_lin_on * 1e15) / weff_um,
        "cgg_sat_on_aF": cgg_sat_on * 1e18,
        "cgg_sat_on_fF_um": (cgg_sat_on * 1e15) / weff_um,
        "c_int_aF": c_int * 1e18,
        "para_ratio_pct": para_ratio_pct,
        "cgs_sat_on_aF": cgs_sat_on * 1e18,
        "cgd_sat_on_aF": cgd_sat_on * 1e18,
        "cgb_sat_on_aF": cgb_sat_on * 1e18,
        "miller_ratio_pct": miller_ratio_pct,
        "q_int_aC": q_int * 1e18,
        "ion_sat_uA": ion_a * 1e6 if ion_a else float("nan"),
        "ion_sat_mA_um": (ion_a / weff_um) * 1e3 if ion_a else float("nan"),
        "ion_iso_uA": ion_iso_a * 1e6 if ion_iso_a else float("nan"),
        "ion_iso_mA_um": (ion_iso_a / weff_um) * 1e3 if ion_iso_a else float("nan"),
        "tau_cvi_ps": tau_cvi_ps,
        "tau_q_ps": tau_q_ps,
        "tau_cvi_iso_ps": tau_cvi_iso_ps,
        "tau_q_iso_ps": tau_q_iso_ps,
        "e_dyn_aJ": e_dyn_aj,
        "e_dyn_fJ_um": e_dyn_fj_um,
        "edp_cvi_aJ_ps": edp_cvi_aj_ps,
        "edp_q_aJ_ps": edp_q_aj_ps,
        "gm_ac_lin_max_uS": gm_ac_lin_max * 1e6,
        "gm_ac_sat_max_uS": gm_ac_sat_max * 1e6,
        "gm_ac_sat_on_uS": gm_ac_sat_on * 1e6,
        "gm_dc_sat_on_uS": gm_dc_sat_on * 1e6 if not math.isnan(gm_dc_sat_on) else float("nan"),
        "gm_dc_ac_diff_pct": gm_dc_ac_diff_pct,
        "ft_GHz": ft_ghz,
        "ft_qs_GHz": ft_qs_ghz,
        "h21_slope_dB_dec": h21_slope,
    }


def fmt(v, spec=".3f"):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return "N/A"
    return format(v, spec)


def print_table(results):
    metrics = [
        ("Weff", "um", "weff_um", ".4f"),
        ("ConsErr (lin / sat)", "%", None, None),
        ("C_para (Vg=0,Vd=0.05)", "aF/fin", "c_para_aF", ".2f"),
        ("C_para / Weff", "fF/um", "c_para_fF_um", ".4f"),
        ("C_gg,on (lin)", "aF/fin", "cgg_lin_on_aF", ".2f"),
        ("C_gg,on (sat)", "aF/fin", "cgg_sat_on_aF", ".2f"),
        ("C_gg,on / Weff (sat)", "fF/um", "cgg_sat_on_fF_um", ".4f"),
        ("C_para / C_gg,on", "%", "para_ratio_pct", ".2f"),
        ("C_gs (sat ON)", "aF/fin", "cgs_sat_on_aF", ".2f"),
        ("C_gd (sat ON)", "aF/fin", "cgd_sat_on_aF", ".2f"),
        ("C_gb (sat ON)", "aF/fin", "cgb_sat_on_aF", ".2f"),
        ("C_gd / C_gg,on", "%", "miller_ratio_pct", ".2f"),
        ("I_on,sat", "uA/fin", "ion_sat_uA", ".2f"),
        ("tau_CV/I", "ps", "tau_cvi_ps", ".4f"),
        ("tau_Q (integral)", "ps", "tau_q_ps", ".4f"),
        ("tau_Q,iso (10nA/um)", "ps", "tau_q_iso_ps", ".4f"),
        ("E_dyn (0.5*Cgg*Vdd^2)", "aJ/fin", "e_dyn_aJ", ".3f"),
        ("E_dyn / Weff", "fJ/um", "e_dyn_fJ_um", ".4f"),
        ("EDP (CV/I)", "aJ*ps", "edp_cvi_aJ_ps", ".3f"),
        ("EDP_Q (integral)", "aJ*ps", "edp_q_aJ_ps", ".3f"),
        ("gm_ac(Vdd) / gm_dc", "uS", None, None),
        ("gm DC-AC diff", "%", "gm_dc_ac_diff_pct", "+.2f"),
        ("f_T (|h21|=1)", "GHz", "ft_GHz", ".2f"),
        ("f_T,qs (gm/2piCgg)", "GHz", "ft_qs_GHz", ".2f"),
        ("h21 slope @ 0 dB", "dB/dec", "h21_slope_dB_dec", ".2f"),
    ]
    headers = ["Metric", "Unit"] + [r["label"] for r in results]
    table = []
    for name, unit, key, spec in metrics:
        vals = []
        for r in results:
            if key is None and "ConsErr" in name:
                vals.append(f"{r['cons_err_lin_pct']:.4f}/{r['cons_err_sat_pct']:.4f}")
            elif key is None and "gm_ac" in name:
                vals.append(f"{fmt(r['gm_ac_sat_on_uS'], '.2f')}/{fmt(r['gm_dc_sat_on_uS'], '.2f')}")
            else:
                vals.append(fmt(r[key], spec))
        table.append([name, unit] + vals)

    widths = [max(len(h), max(len(row[i]) for row in table)) for i, h in enumerate(headers)]
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(sep)
    print("| " + " | ".join(headers[i].ljust(widths[i]) for i in range(len(headers))) + " |")
    print(sep)
    for row in table:
        print("| " + " | ".join(row[i].ljust(widths[i]) for i in range(len(headers))) + " |")
    print(sep)


def main():
    parser = argparse.ArgumentParser(description="Extract FinFET AC small-signal metrics.")
    parser.add_argument("--manifest", help="JSON manifest for batch extraction")
    parser.add_argument("--csv", help="Optional output CSV path")
    parser.add_argument("--cv-lin", help="Linear C-V .plt file")
    parser.add_argument("--cv-sat", help="Saturation C-V .plt file")
    parser.add_argument("--ft-sat", help="Saturation f_T frequency sweep .plt file")
    parser.add_argument("--idvg-sat", help="Optional DC saturation Id-Vg .plt for Ion & gm check")
    parser.add_argument("--idvg-lin", help="Optional DC linear Id-Vg .plt")
    parser.add_argument("--weff", type=float, default=0.076, help="Effective width in um (default 0.076)")
    parser.add_argument("--vdd", type=float, default=0.8, help="Supply voltage Vdd in V (default 0.8)")
    parser.add_argument("--ion", type=float, default=None, help="Manual saturation Ion in A/fin")
    parser.add_argument("--label", default="", help="Label for single run")
    args = parser.parse_args()

    results = []
    if args.manifest:
        with open(args.manifest, "r", encoding="utf-8") as f:
            items = json.load(f)
        for item in items:
            res = extract_single(
                cv_lin_path=item["cv_lin"],
                cv_sat_path=item["cv_sat"],
                ft_sat_path=item["ft_sat"],
                weff_um=item["weff"],
                vdd=item.get("vdd", 0.8),
                ion_a=item.get("ion"),
                ion_iso_a=item.get("ion_iso"),
                idvg_sat_path=item.get("idvg_sat"),
                idvg_lin_path=item.get("idvg_lin"),
                label=item.get("label", ""),
            )
            results.append(res)
    else:
        if not (args.cv_lin and args.cv_sat and args.ft_sat):
            parser.error("Must specify --manifest or all of --cv-lin, --cv-sat, --ft-sat")
        results.append(
            extract_single(
                cv_lin_path=args.cv_lin,
                cv_sat_path=args.cv_sat,
                ft_sat_path=args.ft_sat,
                weff_um=args.weff,
                vdd=args.vdd,
                ion_a=args.ion,
                idvg_sat_path=args.idvg_sat,
                idvg_lin_path=args.idvg_lin,
                label=args.label,
            )
        )

    print_table(results)

    if args.csv and results:
        fieldnames = list(results[0].keys())
        with open(args.csv, "w", encoding="utf-8", newline="\n") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in results:
                writer.writerow(r)
        print(f"Saved CSV summary to {args.csv}")


if __name__ == "__main__":
    main()
