#!/usr/bin/env python3
"""
Extract FinFET electrical metrics from Sentaurus DF-ISE .plt file(s).
Backward-compatible with Stage 5A (default Weff=0.0856 um, Lgate=0.0300 um).
Usage:
  python3 extract_idvg.py [--weff 0.076] [--lgate 0.030] <file1.plt> [file2.plt ...]
"""
import argparse
import math
import os
import re
import sys

# Default: 30nm FinFET (Wfin=14nm, Hfin=40nm, 86deg, Rfin=3nm)
DEFAULT_WEFF_UM = 0.0856
DEFAULT_LGATE_UM = 0.0300


def parse_plt(filepath):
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
    idx_id = cols.index("drain TotalCurrent")
    idx_vd = cols.index("drain OuterVoltage")

    rows = []
    for r in range(0, len(nums), ncol):
        vg = nums[r + idx_vg]
        id_val = abs(nums[r + idx_id])
        vd = nums[r + idx_vd]
        rows.append((vg, id_val, vd))

    # Deduplicate by Vg while preserving order
    clean = []
    for item in rows:
        if not clean or abs(item[0] - clean[-1][0]) > 1e-9:
            clean.append(item)
    return clean


def eval_iso_ioff(vgs, ids, weff_um, target_nA_um):
    """Find Vg_off where Id/Weff = target_nA_um and evaluate Ion at Vg_off + (Vg_max - Vg_min)."""
    i_target = target_nA_um * 1e-9 * weff_um
    vdd = vgs[-1] - vgs[0]
    n = len(vgs)
    extrap_off = False
    vg_off = float("nan")

    for i in range(n - 1):
        if ids[i] > 0 and ids[i + 1] > 0 and (
            (ids[i] <= i_target <= ids[i + 1]) or (ids[i + 1] <= i_target <= ids[i])
        ):
            ly0, ly1 = math.log10(ids[i]), math.log10(ids[i + 1])
            if abs(ly1 - ly0) > 1e-15:
                vg_off = vgs[i] + (math.log10(i_target) - ly0) / (ly1 - ly0) * (vgs[i + 1] - vgs[i])
                break

    if math.isnan(vg_off):
        # Extrapolate using local weak-inversion log-linear slope near the matching end
        if i_target < ids[0] and ids[0] > 0 and ids[1] > 0 and ids[1] > ids[0]:
            ly0, ly1 = math.log10(ids[0]), math.log10(ids[1])
            slope = (ly1 - ly0) / (vgs[1] - vgs[0])
            if slope > 0:
                vg_off = vgs[0] + (math.log10(i_target) - ly0) / slope
                extrap_off = True
        elif i_target > ids[-1] and ids[-2] > 0 and ids[-1] > 0 and ids[-1] > ids[-2]:
            ly0, ly1 = math.log10(ids[-2]), math.log10(ids[-1])
            slope = (ly1 - ly0) / (vgs[-1] - vgs[-2])
            if slope > 0:
                vg_off = vgs[-1] + (math.log10(i_target) - ly1) / slope
                extrap_off = True

    if math.isnan(vg_off):
        return float("nan"), float("nan"), float("nan"), extrap_off, False

    vg_on = vg_off + vdd
    extrap_on = False
    ion_iso = float("nan")

    if vgs[0] <= vg_on <= vgs[-1]:
        for i in range(n - 1):
            if vgs[i] <= vg_on <= vgs[i + 1]:
                t = (vg_on - vgs[i]) / (vgs[i + 1] - vgs[i])
                ion_iso = ids[i] + t * (ids[i + 1] - ids[i])
                break
    elif vg_on > vgs[-1] and (vg_on - vgs[-1]) <= 0.25 and n >= 2:
        slope = (ids[-1] - ids[-2]) / (vgs[-1] - vgs[-2])
        ion_iso = ids[-1] + slope * (vg_on - vgs[-1])
        extrap_on = True

    ion_iso_mA_um = (ion_iso / weff_um) * 1e3 if not math.isnan(ion_iso) else float("nan")
    return vg_off, ion_iso, ion_iso_mA_um, extrap_off, extrap_on


def eval_ion_vov(vgs, ids, weff_um, vth_cc, vov):
    """Linearly interpolate Id at Vg = Vth_cc + vov (returns nan if out of sweep range)."""
    if math.isnan(vth_cc):
        return float("nan"), float("nan"), float("nan")
    vg_eval = vth_cc + vov
    if vg_eval < vgs[0] or vg_eval > vgs[-1]:
        return vg_eval, float("nan"), float("nan")
    for i in range(len(vgs) - 1):
        if vgs[i] <= vg_eval <= vgs[i + 1]:
            t = (vg_eval - vgs[i]) / (vgs[i + 1] - vgs[i])
            id_val = ids[i] + t * (ids[i + 1] - ids[i])
            return vg_eval, id_val, (id_val / weff_um) * 1e3
    return vg_eval, float("nan"), float("nan")


def extract_metrics(filepath, weff_um=DEFAULT_WEFF_UM, lgate_um=DEFAULT_LGATE_UM,
                    iso_ioff=None, vov=None):
    data = parse_plt(filepath)
    if len(data) < 2:
        raise ValueError(f"Too few data points ({len(data)}) in {filepath}")

    vgs = [p[0] for p in data]
    ids = [p[1] for p in data]
    vds = data[-1][2]

    # 1. Transconductance gm = dId / dVgs (central difference)
    gms = []
    n = len(vgs)
    for i in range(n):
        if i == 0:
            gm = (ids[1] - ids[0]) / (vgs[1] - vgs[0])
        elif i == n - 1:
            gm = (ids[-1] - ids[-2]) / (vgs[-1] - vgs[-2])
        else:
            gm = (ids[i + 1] - ids[i - 1]) / (vgs[i + 1] - vgs[i - 1])
        gms.append(gm)

    idx_gm_max = max(range(n), key=lambda i: gms[i])
    gm_max = gms[idx_gm_max]
    vg_at_gm = vgs[idx_gm_max]
    id_at_gm = ids[idx_gm_max]

    # Linear extrapolation Vth: raw intercept and Vds/2-corrected Vth (meaningful for linear regime)
    vth_raw = vg_at_gm - id_at_gm / gm_max
    vth_extrap = vth_raw - 0.5 * vds

    # 2. Constant-current Vth at Icrit = 100 nA * (Weff / Lgate)
    icrit = 100e-9 * (weff_um / lgate_um)
    vth_cc = float("nan")
    for i in range(n - 1):
        if ids[i] > 0 and ids[i + 1] > 0 and ids[i] <= icrit <= ids[i + 1]:
            ly1, ly2 = math.log10(ids[i]), math.log10(ids[i + 1])
            vth_cc = vgs[i] + (math.log10(icrit) - ly1) / (ly2 - ly1) * (vgs[i + 1] - vgs[i])
            break

    # 3. Subthreshold Swing SS (mV/dec) in weak inversion (1e-11 A <= Id <= 1e-7 A)
    ss_list = []
    for i in range(n - 1):
        if 1e-11 <= ids[i] < ids[i + 1] <= 1e-7:
            dec = math.log10(ids[i + 1]) - math.log10(ids[i])
            if dec > 0:
                ss_list.append(1000.0 * (vgs[i + 1] - vgs[i]) / dec)
    # Fallback for higher-Ioff devices where 1e-7 A is still subthreshold/near-threshold
    if not ss_list:
        for i in range(n - 1):
            if 0 < ids[i] < ids[i + 1] <= icrit:
                dec = math.log10(ids[i + 1]) - math.log10(ids[i])
                if dec > 0:
                    ss_list.append(1000.0 * (vgs[i + 1] - vgs[i]) / dec)
    ss_min = min(ss_list) if ss_list else float("nan")
    ss_avg = sum(ss_list) / len(ss_list) if ss_list else float("nan")

    # 4. Ioff (at min Vg), Ion (at max Vg), and Ion/Ioff
    ioff = ids[0]
    ion = ids[-1]
    vg_min = vgs[0]
    vg_max = vgs[-1]
    ratio = ion / ioff if ioff > 0 else float("inf")

    res = {
        "name": os.path.basename(filepath),
        "Vds": vds,
        "Vg_min": vg_min,
        "Vg_max": vg_max,
        "Icrit_nA": icrit * 1e9,
        "Vth_extrap": vth_extrap,
        "Vth_raw": vth_raw,
        "Vth_cc": vth_cc,
        "SS_min": ss_min,
        "SS_avg": ss_avg,
        "gm_max": gm_max,
        "gm_norm": gm_max / weff_um,
        "Ioff": ioff,
        "Ioff_nA_um": (ioff / weff_um) * 1e9,
        "Ion": ion,
        "Ion_uA_um": (ion / weff_um) * 1e6,
        "Ion_mA_um": (ion / weff_um) * 1e3,
        "Ratio": ratio,
    }
    if iso_ioff is not None:
        vg_off, ion_iso, ion_iso_mA_um, ext_off, ext_on = eval_iso_ioff(vgs, ids, weff_um, iso_ioff)
        res["iso_Vg_off"] = vg_off
        res["iso_Ion"] = ion_iso
        res["iso_Ion_mA_um"] = ion_iso_mA_um
        res["iso_ext_off"] = ext_off
        res["iso_ext_on"] = ext_on
    if vov is not None:
        vg_vov, ion_vov, ion_vov_mA_um = eval_ion_vov(vgs, ids, weff_um, vth_cc, vov)
        res["vov_Vg"] = vg_vov
        res["vov_Ion"] = ion_vov
        res["vov_Ion_mA_um"] = ion_vov_mA_um
    return res


def main():
    parser = argparse.ArgumentParser(
        description="Extract FinFET Id-Vg metrics from Sentaurus DF-ISE .plt files."
    )
    parser.add_argument("--weff", type=float, default=DEFAULT_WEFF_UM, help="Effective width Weff in um")
    parser.add_argument("--lgate", type=float, default=DEFAULT_LGATE_UM, help="Gate length Lgate in um")
    parser.add_argument("--iso-ioff", type=float, default=None, help="Target Ioff (nA/um) for iso-Ioff Ion extraction")
    parser.add_argument("--vov", type=float, default=None, help="Overdrive voltage Vov (V) for Ion@(Vth_cc+Vov)")
    parser.add_argument("files", nargs="+", help="One or more DF-ISE .plt files")
    args = parser.parse_args()

    results = [
        extract_metrics(p, args.weff, args.lgate, iso_ioff=args.iso_ioff, vov=args.vov)
        for p in args.files
    ]
    icrit_label = f"Vth (Const-Curr ~{results[0]['Icrit_nA']:.0f}nA)"
    vg_min_lbl = f"{results[0]['Vg_min']:.2f}V"
    vg_max_lbl = f"{results[0]['Vg_max']:.2f}V"

    headers = ["Metric", "Unit"] + [r["name"] for r in results]
    rows = [
        ("Drain Bias Vds", "V", [f"{r['Vds']:.3f}" for r in results]),
        ("Vth (Lin Extrap - Vds/2)", "V", [f"{r['Vth_extrap']:.4f}" for r in results]),
        ("Vth (Raw Intercept)", "V", [f"{r['Vth_raw']:.4f}" for r in results]),
        (icrit_label, "V", [f"{r['Vth_cc']:.4f}" for r in results]),
        ("SS_min (Weak Inversion)", "mV/dec", [f"{r['SS_min']:.2f}" for r in results]),
        ("SS_avg (Weak Inversion)", "mV/dec", [f"{r['SS_avg']:.2f}" for r in results]),
        ("Peak Transconductance gm", "uS", [f"{r['gm_max']*1e6:.2f}" for r in results]),
        ("Normalized gm / Weff", "uS/um", [f"{r['gm_norm']*1e6:.1f}" for r in results]),
        (f"Off Current Ioff (Vg={vg_min_lbl})", "A", [f"{r['Ioff']:.3e}" for r in results]),
        ("Normalized Ioff / Weff", "nA/um", [f"{r['Ioff_nA_um']:.3f}" for r in results]),
        (f"On Current Ion (Vg={vg_max_lbl})", "uA", [f"{r['Ion']*1e6:.2f}" for r in results]),
        ("Normalized Ion / Weff", "uA/um", [f"{r['Ion_uA_um']:.1f}" for r in results]),
        ("Normalized Ion / Weff", "mA/um", [f"{r['Ion_mA_um']:.4f}" for r in results]),
        ("On/Off Ratio (Ion/Ioff)", "-", [f"{r['Ratio']:.2e}" for r in results]),
    ]
    if args.iso_ioff is not None:
        lbl = f"{args.iso_ioff:g}nA/um"
        rows.extend([
            (f"Vg_off (@Ioff={lbl})", "V", [
                f"{r['iso_Vg_off']:.4f}{' [extrap]' if r['iso_ext_off'] else ''}" for r in results
            ]),
            (f"Ion@iso-Ioff ({lbl})", "uA", [
                f"{r['iso_Ion']*1e6:.2f}{' [extrap]' if r['iso_ext_on'] else ''}" for r in results
            ]),
            (f"Ion@iso-Ioff ({lbl})", "mA/um", [
                f"{r['iso_Ion_mA_um']:.4f}{' [extrap]' if r['iso_ext_on'] else ''}" for r in results
            ]),
        ])
    if args.vov is not None:
        vlbl = f"{args.vov:g}V"
        rows.extend([
            (f"Ion@(Vth_cc+{vlbl})", "uA", [f"{r['vov_Ion']*1e6:.2f}" for r in results]),
            (f"Ion@(Vth_cc+{vlbl})", "mA/um", [f"{r['vov_Ion_mA_um']:.4f}" for r in results]),
        ])

    print(f"Normalization: Weff = {args.weff:.4f} um, Lgate = {args.lgate:.4f} um")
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

    # Compute DIBL when both linear (|Vds| <= 0.15 V) and saturation (|Vds| >= 0.50 V) curves are provided
    lin_curves = [r for r in results if abs(r["Vds"]) <= 0.15]
    sat_curves = [r for r in results if abs(r["Vds"]) >= 0.50]
    if lin_curves and sat_curves:
        r_lin = lin_curves[0]
        r_sat = sat_curves[0]
        dv = abs(r_sat["Vds"]) - abs(r_lin["Vds"])
        if dv > 0 and not math.isnan(r_lin["Vth_cc"]) and not math.isnan(r_sat["Vth_cc"]):
            dibl_cc = 1000.0 * (r_lin["Vth_cc"] - r_sat["Vth_cc"]) / dv
            print(f"DIBL (Const-Curr, {r_lin['name']} vs {r_sat['name']}): {dibl_cc:.2f} mV/V")


if __name__ == "__main__":
    main()
