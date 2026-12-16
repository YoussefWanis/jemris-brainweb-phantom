#!/usr/bin/env python3
"""Gate 7: Sub-pixel PSF analysis (centre vs +60 mm off-centre) across 0(0.1)..1043 Hz."""
import json, pathlib
import h5py
import numpy as np
import pandas as pd
from scipy.ndimage import map_coordinates, spline_filter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = pathlib.Path("/home/wanis/study_work/study_v2/gate7_psf")
# Use 0.1 Hz regularized baseline for 0 Hz (avoids JEMRIS Bloch_CV_Model exact-df=0 singularity; Q=0.00099 cycles)
OFFSET_SPECS = [
    (0,    "df0p1", 0.1),
    (50,   "df50",  50.0),
    (100,  "df100", 100.0),
    (132,  "df132", 132.0),
    (200,  "df200", 200.0),
    (300,  "df300", 300.0),
    (600,  "df600", 600.0),
    (1043, "df1043", 1043.0),
]
T_READ_S = 9.878e-3
UP = 8      # 8x Fourier zero-padding -> 0.125 mm sub-pixel grid (smoothly cubic-interpolated to 0.05 mm radial step)
HALF_W = 44 # +/- 44 mm patch (fits inside 220x220 even at x=170 -> 170+44=214 < 220!)

def load_cpx_aligned(cdir):
    with h5py.File(cdir / "recon.h5", "r") as f:
        grp = f[list(f.keys())[0]]
        mag = np.squeeze(grp["image_1/data"][()]).astype(float)
        ph  = np.squeeze(grp["image_2/data"][()]).astype(float)
    return (mag * np.exp(1j * ph)).T  # verified ORIENT = "T"

def fft_upsample_patch(cpx, cx_int, cy_int, half_w=HALF_W, up=UP):
    patch = cpx[cx_int - half_w:cx_int + half_w + 1, cy_int - half_w:cy_int + half_w + 1]
    N = patch.shape[0]
    F = np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(patch)))
    M = N * up
    F_pad = np.zeros((M, M), dtype=np.complex128)
    s = (M - N) // 2
    F_pad[s:s + N, s:s + N] = F
    up_patch = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(F_pad))) * (up ** 2)
    return np.abs(up_patch), up_patch

def radial_profile(mag_up, x0_u, y0_u, up=UP, r_max_mm=36.0, dr_mm=0.05, n_ang=180):
    coeffs = spline_filter(mag_up, order=3)
    rs = np.arange(0.0, r_max_mm + 1e-9, dr_mm)
    thetas = np.linspace(0.0, 2.0 * np.pi, n_ang, endpoint=False)
    cos_t = np.cos(thetas)[None, :]
    sin_t = np.sin(thetas)[None, :]
    xs = x0_u + (rs[:, None] * up) * cos_t
    ys = y0_u + (rs[:, None] * up) * sin_t
    vals = map_coordinates(coeffs, [xs.ravel(), ys.ravel()], order=3, prefilter=False).reshape(len(rs), n_ang)
    prof = vals.mean(axis=1)
    # Exact center value
    prof[0] = float(map_coordinates(coeffs, [[x0_u], [y0_u]], order=3, prefilter=False)[0])
    return rs, prof

def outer_fwhm_from_profile(rs, prof):
    pmax = float(np.max(prof))
    half = 0.5 * pmax
    above = np.where(prof >= half)[0]
    if len(above) == 0:
        return 0.0
    last = int(above[-1])
    if last >= len(rs) - 1:
        return float(2.0 * rs[-1])
    y0, y1 = prof[last], prof[last + 1]
    frac = (half - y0) / (y1 - y0) if (y1 != y0) else 0.0
    r_half = rs[last] + frac * (rs[last + 1] - rs[last])
    return float(2.0 * r_half)

def cut_outer_fwhm(line, up=UP):
    pmax = float(np.max(line))
    half = 0.5 * pmax
    above = np.where(line >= half)[0]
    if len(above) < 2:
        return 0.0
    i_l, i_r = int(above[0]), int(above[-1])
    x_l = (i_l - 1) + (half - line[i_l - 1]) / (line[i_l] - line[i_l - 1]) if (i_l > 0 and line[i_l] != line[i_l - 1]) else float(i_l)
    x_r = i_r + (half - line[i_r]) / (line[i_r + 1] - line[i_r]) if (i_r < len(line) - 1 and line[i_r + 1] != line[i_r]) else float(i_r)
    return float((x_r - x_l) / up)

# Locate exact sub-pixel centres from 0.1 Hz reference
centers_info = {}
patches_mag = {}
profiles = {}

for pos in ["center", "off60"]:
    cpx0 = load_cpx_aligned(BASE / f"{pos}_df0p1")
    mag0 = np.abs(cpx0)
    cx_int, cy_int = np.unravel_index(np.argmax(mag0), mag0.shape)
    mag0_up, _ = fft_upsample_patch(cpx0, cx_int, cy_int)
    M = mag0_up.shape[0]
    mid = M // 2
    win = mag0_up[mid - 2 * UP:mid + 2 * UP + 1, mid - 2 * UP:mid + 2 * UP + 1]
    dx_u, dy_u = np.unravel_index(np.argmax(win), win.shape)
    x0_u = mid - 2 * UP + dx_u
    y0_u = mid - 2 * UP + dy_u
    x0_mm = cx_int + (x0_u - mid) / UP
    y0_mm = cy_int + (y0_u - mid) / UP
    centers_info[pos] = {
        "cx_int": int(cx_int), "cy_int": int(cy_int),
        "x0_u": float(x0_u), "y0_u": float(y0_u),
        "x0_mm": float(x0_mm), "y0_mm": float(y0_mm),
        "peak0_2d": float(mag0_up[x0_u, y0_u]),
    }
    print(f"{pos:6s} df=0(0.1Hz) peak: int=({cx_int},{cy_int}), subpix=({x0_mm:.4f}, {y0_mm:.4f}) mm, peak={mag0_up[x0_u, y0_u]:.6f}")

dx_shift = centers_info["off60"]["x0_mm"] - centers_info["center"]["x0_mm"]
dy_shift = centers_info["off60"]["y0_mm"] - centers_info["center"]["y0_mm"]
print(f"Measured off60 - center displacement: dx = {dx_shift:+.4f} mm, dy = {dy_shift:+.4f} mm\n")

rows = []
for pos in ["center", "off60"]:
    ci = centers_info[pos]
    peak0_2d = ci["peak0_2d"]
    for df_nom, tag, df_actual in OFFSET_SPECS:
        cpx = load_cpx_aligned(BASE / f"{pos}_{tag}")
        mag_up, _ = fft_upsample_patch(cpx, ci["cx_int"], ci["cy_int"])
        patches_mag[(pos, df_nom)] = mag_up
        rs, prof = radial_profile(mag_up, ci["x0_u"], ci["y0_u"], r_max_mm=36.0, dr_mm=0.05, n_ang=180)
        profiles[(pos, df_nom)] = (rs, prof)

        M = mag_up.shape[0]
        X, Y = np.ogrid[:M, :M]
        R_mm = np.sqrt((X - ci["x0_u"])**2 + (Y - ci["y0_u"])**2) / UP
        peak_2d = float(np.max(mag_up[R_mm <= 36.0]))
        peak_rad = float(np.max(prof))
        r_peak = float(rs[np.argmax(prof)])
        i_center = float(prof[0])
        c2p_rad = i_center / peak_rad if peak_rad > 0 else 0.0
        c2p_2d = i_center / peak_2d if peak_2d > 0 else 0.0

        fwhm_rad = outer_fwhm_from_profile(rs, prof)
        x_idx = int(round(ci["x0_u"]))
        y_idx = int(round(ci["y0_u"]))
        fwhm_x = cut_outer_fwhm(mag_up[:, y_idx], up=UP)
        fwhm_y = cut_outer_fwhm(mag_up[x_idx, :], up=UP)

        if r_peak <= 0.30 and c2p_rad >= 0.98:
            morph = "single-peaked"
        elif c2p_rad >= 0.85:
            morph = "flat-top/weak-dip"
        else:
            morph = "ring-like"

        Q = df_nom * T_READ_S
        rows.append({
            "pos": pos,
            "df_hz": df_nom,
            "df_sim_hz": df_actual,
            "Q": round(Q, 4),
            "peak_2d": peak_2d,
            "peak_rel_2d": peak_2d / peak0_2d,
            "fwhm_rad_mm": fwhm_rad,
            "fwhm_x_mm": fwhm_x,
            "fwhm_y_mm": fwhm_y,
            "r_peak_mm": r_peak,
            "center_to_peak_rad": c2p_rad,
            "morphology": morph,
        })

df_res = pd.DataFrame(rows)

# Shift-invariance check (+/- 34 mm patches aligned on exact peaks)
si_rows = []
half_u = 34 * UP
for df_nom, _, _ in OFFSET_SPECS:
    mc = patches_mag[("center", df_nom)]
    mo = patches_mag[("off60", df_nom)]
    xc, yc = int(round(centers_info["center"]["x0_u"])), int(round(centers_info["center"]["y0_u"]))
    xo, yo = int(round(centers_info["off60"]["x0_u"])), int(round(centers_info["off60"]["y0_u"]))
    pc = mc[xc - half_u:xc + half_u + 1, yc - half_u:yc + half_u + 1]
    po = mo[xo - half_u:xo + half_u + 1, yo - half_u:yo + half_u + 1]
    rel_l2 = float(np.linalg.norm(po - pc) / np.linalg.norm(pc))
    rc = df_res[(df_res["pos"] == "center") & (df_res["df_hz"] == df_nom)].iloc[0]
    ro = df_res[(df_res["pos"] == "off60") & (df_res["df_hz"] == df_nom)].iloc[0]
    si_rows.append({
        "df_hz": df_nom,
        "Q": rc["Q"],
        "patch_relL2_off60_vs_center": rel_l2,
        "d_fwhm_rad_mm": float(ro["fwhm_rad_mm"] - rc["fwhm_rad_mm"]),
        "d_peak_rel_2d": float(ro["peak_rel_2d"] - rc["peak_rel_2d"]),
        "d_c2p_rad": float(ro["center_to_peak_rad"] - rc["center_to_peak_rad"]),
    })

df_si = pd.DataFrame(si_rows)
df_res.to_csv(BASE / "gate7_psf_metrics.csv", index=False)
df_si.to_csv(BASE / "gate7_shift_invariance.csv", index=False)
(BASE / "gate7_psf_summary.json").write_text(json.dumps({
    "centers": centers_info,
    "displacement_mm": {"dx": dx_shift, "dy": dy_shift},
    "metrics": rows,
    "shift_invariance": si_rows,
}, indent=2))

cols = ["df_hz", "Q", "fwhm_rad_mm", "fwhm_x_mm", "fwhm_y_mm", "peak_rel_2d", "r_peak_mm", "center_to_peak_rad", "morphology"]
print("=== GATE 7 PSF METRICS (CENTER, 0 Hz regularized at 0.1 Hz) ===")
print(df_res[df_res["pos"] == "center"][cols].to_string(index=False))

print("\n=== GATE 7 PSF METRICS (OFF-CENTER +60 mm, 0 Hz regularized at 0.1 Hz) ===")
print(df_res[df_res["pos"] == "off60"][cols].to_string(index=False))

print("\n=== SHIFT-INVARIANCE (OFF60 vs CENTER) ===")
print(df_si.to_string(index=False))

# Figure 1: 2D PSF montage (+/- 32 mm so even 1043 Hz ring is fully visible!)
fig, ax = plt.subplots(2, len(OFFSET_SPECS), figsize=(19.5, 5.6))
z_u = 32 * UP
for r_idx, pos in enumerate(["center", "off60"]):
    xc, yc = int(round(centers_info[pos]["x0_u"])), int(round(centers_info[pos]["y0_u"]))
    for c_idx, (df_nom, _, _) in enumerate(OFFSET_SPECS):
        m = patches_mag[(pos, df_nom)]
        crop = m[xc - z_u:xc + z_u + 1, yc - z_u:yc + z_u + 1]
        row = df_res[(df_res["pos"] == pos) & (df_res["df_hz"] == df_nom)].iloc[0]
        ax[r_idx, c_idx].imshow(crop.T / (crop.max() + 1e-12), origin="lower", cmap="inferno",
                                extent=[-32, 32, -32, 32], vmin=0, vmax=1)
        if r_idx == 0:
            ax[r_idx, c_idx].set_title(
                f"{df_nom} Hz (Q={row['Q']:.2f})\nFWHM={row['fwhm_rad_mm']:.2f} mm, pk={row['peak_rel_2d']:.3f}",
                fontsize=8.5
            )
        else:
            ax[r_idx, c_idx].set_title(
                f"FWHM={row['fwhm_rad_mm']:.2f} mm, pk={row['peak_rel_2d']:.3f}",
                fontsize=8.5
            )
        if c_idx == 0:
            ax[r_idx, c_idx].set_ylabel(f"{pos}\ny [mm]", fontsize=9)
        else:
            ax[r_idx, c_idx].set_yticks([])
        ax[r_idx, c_idx].set_xticks([-25, 0, 25])
        ax[r_idx, c_idx].tick_params(labelsize=7)
plt.suptitle("Gate 7: Spiral-Out 2D PSF vs Off-Resonance (±32 mm FOV, self-normalized; 0 Hz evaluated at 0.1 Hz)", fontsize=11.5, y=0.99)
plt.tight_layout()
plt.savefig(BASE / "gate7_psf_2d_montage.png", dpi=140)
plt.close()

# Figure 2: Radial profiles + FWHM / Peak / Center-to-Peak curves
fig, ax = plt.subplots(2, 2, figsize=(13.5, 9.5))
colors = plt.cm.viridis(np.linspace(0.05, 0.95, len(OFFSET_SPECS)))
for i, (df_nom, _, _) in enumerate(OFFSET_SPECS):
    rs, p_c = profiles[("center", df_nom)]
    _,  p_o = profiles[("off60", df_nom)]
    Q = df_nom * T_READ_S
    ax[0, 0].plot(rs, p_c / profiles[("center", 0)][1][0], color=colors[i], lw=1.8, label=f"{df_nom} Hz (Q={Q:.2f})")
    ax[0, 1].plot(rs, p_c / np.max(p_c), color=colors[i], lw=1.8, label=f"{df_nom} Hz")
    ax[0, 1].plot(rs, p_o / np.max(p_o), color=colors[i], lw=1.0, ls="--", alpha=0.8)

ax[0, 0].set_xlim(0, 32); ax[0, 0].set_xlabel("Radius r [mm]"); ax[0, 0].set_ylabel("Radial PSF / Peak(0 Hz)")
ax[0, 0].set_title("Azimuthal Radial PSF (centre, relative to 0 Hz peak)"); ax[0, 0].legend(fontsize=8); ax[0, 0].grid(alpha=0.3)

ax[0, 1].set_xlim(0, 32); ax[0, 1].set_xlabel("Radius r [mm]"); ax[0, 1].set_ylabel("Radial PSF / own max")
ax[0, 1].set_title("Normalized Radial PSF (solid=centre, dashed=+60 mm)"); ax[0, 1].axhline(0.5, color="gray", ls=":", lw=1); ax[0, 1].grid(alpha=0.3)

sub_c = df_res[df_res["pos"] == "center"]
sub_o = df_res[df_res["pos"] == "off60"]
ax[1, 0].plot(sub_c["Q"], sub_c["fwhm_rad_mm"], "o-", lw=2, label="FWHM_rad (centre)")
ax[1, 0].plot(sub_o["Q"], sub_o["fwhm_rad_mm"], "s--", lw=1.5, label="FWHM_rad (+60 mm)")
ax[1, 0].plot(sub_c["Q"], 2 * sub_c["r_peak_mm"], "^:", lw=1.5, label="Ring diameter 2·r_peak (centre)")
ax[1, 0].axvline(1.3, color="red", ls="--", alpha=0.6, label="Q = 1.3 (132 Hz)")
ax[1, 0].set_xlabel("Q = Δf × T_read [cycles]"); ax[1, 0].set_ylabel("Width / Diameter [mm]")
ax[1, 0].set_title("PSF FWHM & Ring Diameter vs Q (monotonically growing)"); ax[1, 0].legend(fontsize=8); ax[1, 0].grid(alpha=0.3)

ax[1, 1].plot(sub_c["Q"], sub_c["peak_rel_2d"], "o-", lw=2, label="Peak rel to 0 Hz (centre)")
ax[1, 1].plot(sub_o["Q"], sub_o["peak_rel_2d"], "s--", lw=1.5, label="Peak rel to 0 Hz (+60 mm)")
ax[1, 1].plot(sub_c["Q"], sub_c["center_to_peak_rad"], "d-", lw=2, label="Center/Peak I(0)/I_max (centre)")
ax[1, 1].plot(sub_o["Q"], sub_o["center_to_peak_rad"], "x--", lw=1.5, label="Center/Peak I(0)/I_max (+60 mm)")
ax[1, 1].axvline(1.3, color="red", ls="--", alpha=0.6, label="Q = 1.3 (132 Hz)")
ax[1, 1].set_xlabel("Q = Δf × T_read [cycles]"); ax[1, 1].set_ylabel("Normalized ratio")
ax[1, 1].set_title("Relative Peak & Morphology I(0)/I_max vs Q"); ax[1, 1].legend(fontsize=8); ax[1, 1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig(BASE / "gate7_psf_curves.png", dpi=140)
plt.close()
print("\nSaved updated figures in:", BASE)
