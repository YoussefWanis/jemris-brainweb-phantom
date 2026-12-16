#!/usr/bin/env python3
"""Gate 5 quantitative analysis and visualization for deterministic 4 mm spiral-out 7 T study."""
import json, pathlib
import h5py
import numpy as np
import pandas as pd
from scipy.ndimage import zoom, binary_dilation
from skimage.metrics import structural_similarity as ssim, peak_signal_noise_ratio as psnr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = pathlib.Path("/home/wanis/study_work/study_v2/res4_det_nn")
CASES = ["ref", "cs", "chi", "cs_chi"]
HZ2RADS = 2.0 * np.pi

# Load verified ORIENT transform
orient_info = json.loads(pathlib.Path("/home/wanis/study_work/study_v2/orient.json").read_text())
ORIENT = orient_info["orient"]
assert ORIENT == "T", f"Unexpected ORIENT: {ORIENT}"

def apply_orient(arr):
    return arr.T

# Load all cases
mags_220, phs_220, cpx_220 = {}, {}, {}
mags_55, df_55 = {}, {}
m0_55 = None
cavity_vox = None

for c in CASES:
    cdir = BASE / c
    with h5py.File(cdir / "recon.h5", "r") as f:
        grp = f[list(f.keys())[0]]
        mag = np.squeeze(grp["image_1/data"][()]).astype(float)
        ph  = np.squeeze(grp["image_2/data"][()]).astype(float)
    np.save(cdir / "img.npy", mag)
    np.save(cdir / "phase.npy", ph)
    mag_a = apply_orient(mag)
    ph_a  = apply_orient(ph)
    mags_220[c] = mag_a
    phs_220[c]  = ph_a
    cpx_220[c]  = mag_a * np.exp(1j * ph_a)
    mags_55[c]  = mag_a.reshape(55, 4, 55, 4).mean(axis=(1, 3))
    with h5py.File(cdir / "sample.h5", "r") as f:
        d = f["sample/data"][()]
        if m0_55 is None:
            m0_55 = d[..., 0].astype(float)
        df_55[c] = d[..., 4].astype(float) / HZ2RADS
    params = json.loads((cdir / "params.json").read_text())
    if cavity_vox is None:
        cavity_vox = tuple(params["cavity_centre_vox"])

# Build anatomical ROI masks in 55x55 (4 mm) and 220x220 (1 mm)
# Note: cavity_centre_vox is in pre-fit2d coordinates of lab (46x55); compute fitted 55x55 position directly from labels
head_55 = m0_55 > 0
fat_55  = df_55["cs"] != 0
near_fat_55 = binary_dilation(fat_55, iterations=3) & head_55  # <= 12 mm from fat, inside head
near_fat_all_55 = binary_dilation(fat_55, iterations=3)         # <= 12 mm incl. halo outside head

# Locate anterior cavity directly from the air pocket inside anterior head in m0_55
# In 55x55 fit2d, offset ox0 = (55 - 46)//2 = 4, oy0 = (55 - 55)//2 = 0
cx_55 = cavity_vox[0] + (55 - 46) // 2
cy_55 = cavity_vox[1]
X55, Y55 = np.ogrid[:55, :55]
dist_cav_55 = np.sqrt((X55 - cx_55)**2 + (Y55 - cy_55)**2) * 4.0  # mm
peri_cav_55 = (dist_cav_55 <= 24.0) & head_55                     # within 24 mm of cavity centre
deep_int_55 = head_55 & (~binary_dilation(fat_55, iterations=5)) & (dist_cav_55 > 28.0)

# High-field susceptibility ROI: |df_chi| >= 100 Hz inside head
high_chi_55 = head_55 & (np.abs(df_55["chi"]) >= 100.0)
low_chi_55  = head_55 & (np.abs(df_55["chi"]) < 50.0)

def up4(mask):
    return zoom(mask.astype(float), 4.0, order=0) > 0.5

head_220 = up4(head_55)
fat_220 = up4(fat_55)
near_fat_all_220 = up4(near_fat_all_55)
peri_cav_220 = up4(peri_cav_55)
deep_int_220 = up4(deep_int_55)
high_chi_220 = up4(high_chi_55)

print(f"Cavity centre in 55x55: ({cx_55}, {cy_55}) [pre-fit2d: {cavity_vox}]")
print(f"ROI voxel counts (55x55): head={head_55.sum()}, fat={fat_55.sum()}, near_fat_all={near_fat_all_55.sum()}, "
      f"peri_cav={peri_cav_55.sum()}, deep_int={deep_int_55.sum()}, high_chi(|df|>=100Hz)={high_chi_55.sum()}")

def rel_l2(a, b, mask=None):
    if mask is None:
        return float(np.linalg.norm(a - b) / np.linalg.norm(b))
    return float(np.linalg.norm(a[mask] - b[mask]) / np.linalg.norm(b[mask]))

rows = []
ref220 = mags_220["ref"]
ref55  = mags_55["ref"]
for c in CASES:
    m220 = mags_220[c]
    m55  = mags_55[c]
    df_h = df_55[c][head_55]
    row = {
        "case": c,
        "df_min_hz": float(df_h.min()),
        "df_max_hz": float(df_h.max()),
        "df_abs_p95_hz": float(np.percentile(np.abs(df_h), 95)),
        "relL2_220_global": rel_l2(m220, ref220),
        "relL2_220_head": rel_l2(m220, ref220, head_220),
        "relL2_220_fat": rel_l2(m220, ref220, fat_220),
        "relL2_220_near_fat": rel_l2(m220, ref220, near_fat_all_220),
        "relL2_220_peri_cav": rel_l2(m220, ref220, peri_cav_220),
        "relL2_220_high_chi": rel_l2(m220, ref220, high_chi_220),
        "relL2_220_deep_int": rel_l2(m220, ref220, deep_int_220),
        "ssim_220": float(ssim(ref220, m220, data_range=ref220.max())),
        "psnr_220": float("inf") if c == "ref" else float(psnr(ref220, m220, data_range=ref220.max())),
        "relL2_55_global": rel_l2(m55, ref55),
        "relL2_55_head": rel_l2(m55, ref55, head_55),
        "relL2_55_fat": rel_l2(m55, ref55, fat_55),
        "relL2_55_near_fat": rel_l2(m55, ref55, near_fat_all_55),
        "relL2_55_peri_cav": rel_l2(m55, ref55, peri_cav_55),
        "relL2_55_high_chi": rel_l2(m55, ref55, high_chi_55),
        "relL2_55_deep_int": rel_l2(m55, ref55, deep_int_55),
        "ssim_55": float(ssim(ref55, m55, data_range=ref55.max())),
        "mean_ratio_55_fat": float(m55[fat_55].mean() / ref55[fat_55].mean()),
        "mean_ratio_55_peri_cav": float(m55[peri_cav_55].mean() / ref55[peri_cav_55].mean()),
        "mean_ratio_55_high_chi": float(m55[high_chi_55].mean() / ref55[high_chi_55].mean()),
        "mean_ratio_55_deep_int": float(m55[deep_int_55].mean() / ref55[deep_int_55].mean()),
    }
    rows.append(row)

df_metrics = pd.DataFrame(rows)
df_metrics.to_csv(BASE / "gate5_metrics.csv", index=False)

# Interaction / additivity check
d_cs_220  = mags_220["cs"] - ref220
d_chi_220 = mags_220["chi"] - ref220
d_both_220 = mags_220["cs_chi"] - ref220
nonlin_mag_220 = float(np.linalg.norm(d_both_220 - (d_cs_220 + d_chi_220)) / np.linalg.norm(d_both_220))
cs_on_chi_220  = float(np.linalg.norm(mags_220["cs_chi"] - mags_220["chi"]) / np.linalg.norm(ref220))

d_cs_cpx  = cpx_220["cs"] - cpx_220["ref"]
d_chi_cpx = cpx_220["chi"] - cpx_220["ref"]
d_both_cpx = cpx_220["cs_chi"] - cpx_220["ref"]
nonlin_cpx_220 = float(np.linalg.norm(d_both_cpx - (d_cs_cpx + d_chi_cpx)) / np.linalg.norm(d_both_cpx))

d_cs_55  = mags_55["cs"] - ref55
d_chi_55 = mags_55["chi"] - ref55
d_both_55 = mags_55["cs_chi"] - ref55
nonlin_mag_55 = float(np.linalg.norm(d_both_55 - (d_cs_55 + d_chi_55)) / np.linalg.norm(d_both_55))

# Also check k-space linearity directly (note: in signals.h5, spins are summed linearly,
# so cs_chi - ref == (cs - ref) + (chi - ref) EXCEPT on the 18 fat spins where BOTH cs and chi act!)
def load_k(c):
    with h5py.File(BASE / c / "signals.h5", "r") as f:
        s = f["signal/channels/00"][()]
    return s[:, 0] + 1j * s[:, 1]

k_ref, k_cs, k_chi, k_both = (load_k(c) for c in CASES)
k_nonlin = float(np.linalg.norm((k_both - k_ref) - ((k_cs - k_ref) + (k_chi - k_ref))) / np.linalg.norm(k_both - k_ref))
k_cs_rel = float(np.linalg.norm(k_cs - k_ref) / np.linalg.norm(k_ref))
k_chi_rel = float(np.linalg.norm(k_chi - k_ref) / np.linalg.norm(k_ref))
k_both_rel = float(np.linalg.norm(k_both - k_ref) / np.linalg.norm(k_ref))

summary = {
    "orient": ORIENT,
    "cavity_centre_55": [cx_55, cy_55],
    "roi_counts_55": {
        "head": int(head_55.sum()),
        "fat": int(fat_55.sum()),
        "near_fat_all": int(near_fat_all_55.sum()),
        "peri_cav": int(peri_cav_55.sum()),
        "high_chi_ge100Hz": int(high_chi_55.sum()),
        "deep_int": int(deep_int_55.sum()),
    },
    "interaction": {
        "nonlin_mag_220": nonlin_mag_220,
        "nonlin_cpx_220": nonlin_cpx_220,
        "nonlin_mag_55": nonlin_mag_55,
        "cs_on_chi_relL2_220": cs_on_chi_220,
        "kspace_cs_relL2": k_cs_rel,
        "kspace_chi_relL2": k_chi_rel,
        "kspace_cs_chi_relL2": k_both_rel,
        "kspace_nonlin": k_nonlin,
    },
    "metrics": rows,
}
(BASE / "gate5_metrics.json").write_text(json.dumps(summary, indent=2))

print("\n=== GATE 5 SUMMARY TABLE (220x220 aligned, ORIENT=T) ===")
cols220 = ["case", "df_min_hz", "df_max_hz", "relL2_220_global", "relL2_220_fat",
           "relL2_220_near_fat", "relL2_220_peri_cav", "relL2_220_high_chi", "relL2_220_deep_int", "ssim_220", "psnr_220"]
print(df_metrics[cols220].to_string(index=False))

print("\n=== GATE 5 SUMMARY TABLE (55x55 4x4 block-averaged, ORIENT=T) ===")
cols55 = ["case", "relL2_55_global", "relL2_55_fat", "relL2_55_near_fat",
          "relL2_55_peri_cav", "relL2_55_high_chi", "relL2_55_deep_int", "ssim_55",
          "mean_ratio_55_fat", "mean_ratio_55_peri_cav", "mean_ratio_55_high_chi"]
print(df_metrics[cols55].to_string(index=False))

print("\n=== ADDITIVITY / INTERACTION CHECK ===")
print(f"  k-space rel L2: cs={k_cs_rel:.4%}, chi={k_chi_rel:.4%}, cs_chi={k_both_rel:.4%}, nonlin={k_nonlin:.4%}")
print(f"  220x220 mag nonlin ||d_both - (d_cs+d_chi)|| / ||d_both|| = {nonlin_mag_220:.4%}")
print(f"  220x220 cpx nonlin = {nonlin_cpx_220:.4%}")
print(f"  55x55   mag nonlin = {nonlin_mag_55:.4%}")
print(f"  220x220 ||cs_chi - chi|| / ||ref|| = {cs_on_chi_220:.4%} (vs ||cs - ref|| / ||ref|| = {rows[1]['relL2_220_global']:.4%})")

# Figure 1: 55x55 block-averaged 3x4 comparison (clean anatomical view)
fig, ax = plt.subplots(3, 4, figsize=(15.5, 11.5))
vmax55 = ref55.max()
dmax55 = max(np.max(np.abs(mags_55[c] - ref55)) for c in CASES)
for i, c in enumerate(CASES):
    # Row 0: off-resonance map
    im0 = ax[0, i].imshow(df_55[c].T, origin="lower", cmap="RdBu_r", vmin=-1100, vmax=1100)
    ax[0, i].set_title(f"{c}: $\\Delta f$ [{rows[i]['df_min_hz']:.0f}, {rows[i]['df_max_hz']:.0f}] Hz", fontsize=10)
    if i == 3:
        plt.colorbar(im0, ax=ax[0, i], fraction=0.046, label="Hz")
    # Row 1: recon mag (55x55)
    ax[1, i].imshow(mags_55[c].T, origin="lower", cmap="gray", vmin=0, vmax=vmax55)
    ax[1, i].set_title(f"{c} recon (55x55 blk)\nSSIM={rows[i]['ssim_55']:.4f}", fontsize=10)
    # Row 2: signed diff (case - ref)
    diff = mags_55[c] - ref55
    im2 = ax[2, i].imshow(diff.T, origin="lower", cmap="RdBu_r", vmin=-dmax55, vmax=dmax55)
    ax[2, i].set_title(
        f"{c} - ref (55x55)\n"
        f"glob={rows[i]['relL2_55_global']:.1%}, fat={rows[i]['relL2_55_fat']:.1%}, cav={rows[i]['relL2_55_peri_cav']:.1%}",
        fontsize=9.5
    )
    if i == 3:
        plt.colorbar(im2, ax=ax[2, i], fraction=0.046)
for a in ax.ravel():
    a.axis("off")
plt.suptitle("Gate 5: 7 T Spiral-Out GRE Off-Resonance Comparison (4 mm det., slice 90, ORIENT=T)", fontsize=13, y=0.99)
plt.tight_layout()
plt.savefig(BASE / "gate5_compare_55.png", dpi=140)
plt.close()

# Figure 2: Full 220x220 2x4 comparison + ROI overlay panel
fig, ax = plt.subplots(2, 4, figsize=(15.5, 7.8))
vmax220 = ref220.max()
dmax220 = max(np.max(np.abs(mags_220[c] - ref220)) for c in CASES)
for i, c in enumerate(CASES):
    ax[0, i].imshow(mags_220[c].T, origin="lower", cmap="gray", vmin=0, vmax=vmax220)
    ax[0, i].set_title(f"{c} (220x220)\nSSIM={rows[i]['ssim_220']:.4f}", fontsize=10)
    diff = mags_220[c] - ref220
    im2 = ax[1, i].imshow(diff.T, origin="lower", cmap="RdBu_r", vmin=-dmax220, vmax=dmax220)
    ax[1, i].set_title(
        f"{c} - ref (220x220)\n"
        f"glob={rows[i]['relL2_220_global']:.1%}, fat={rows[i]['relL2_220_fat']:.1%}, cav={rows[i]['relL2_220_peri_cav']:.1%}",
        fontsize=9.5
    )
    if i == 3:
        plt.colorbar(im2, ax=ax[1, i], fraction=0.046)
for a in ax.ravel():
    a.axis("off")
plt.suptitle("Gate 5: Full 220x220 Recon Grid (4 mm det., slice 90, ORIENT=T)", fontsize=13, y=0.99)
plt.tight_layout()
plt.savefig(BASE / "gate5_compare_220.png", dpi=140)
plt.close()

# Figure 3: ROI map visualization for full transparency
fig, ax = plt.subplots(1, 3, figsize=(12, 4))
roi_rgb = np.zeros((55, 55, 3))
roi_rgb[head_55] = [0.25, 0.25, 0.25]
roi_rgb[deep_int_55] = [0.3, 0.6, 0.3]
roi_rgb[peri_cav_55] = [0.9, 0.5, 0.1]
roi_rgb[fat_55] = [0.2, 0.6, 1.0]
ax[0].imshow(roi_rgb.transpose(1, 0, 2), origin="lower")
ax[0].set_title("ROIs: Blue=Fat(18), Orange=Peri-Cavity,\nGreen=Deep Interior, Gray=Other Head")
im1 = ax[1].imshow(df_55["chi"].T, origin="lower", cmap="RdBu_r", vmin=-500, vmax=500)
ax[1].contour(high_chi_55.T, levels=[0.5], colors="lime", linewidths=1.0)
ax[1].set_title("chi $\\Delta f$ (Hz) + lime=|df|>=100 Hz")
plt.colorbar(im1, ax=ax[1], fraction=0.046)
# Nonlinearity map: (cs_chi - ref) - ((cs - ref) + (chi - ref))
nl_map = (mags_55["cs_chi"] - ref55) - ((mags_55["cs"] - ref55) + (mags_55["chi"] - ref55))
im2 = ax[2].imshow(nl_map.T, origin="lower", cmap="RdBu_r", vmin=-dmax55/2, vmax=dmax55/2)
ax[2].set_title(f"Interaction residual (55x55)\nnonlin={nonlin_mag_55:.1%}")
plt.colorbar(im2, ax=ax[2], fraction=0.046)
for a in ax: a.axis("off")
plt.tight_layout()
plt.savefig(BASE / "gate5_rois_and_interaction.png", dpi=130)
plt.close()
print("\nSaved figures in:", BASE)
