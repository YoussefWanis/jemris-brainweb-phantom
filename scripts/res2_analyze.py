#!/usr/bin/env python3
"""2 mm quantitative analysis and 4 mm -> 2 mm convergence comparison."""
import json, pathlib, sys
import h5py
import numpy as np
import pandas as pd
from scipy.ndimage import zoom, binary_dilation
from skimage.metrics import structural_similarity as ssim, peak_signal_noise_ratio as psnr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, "/home/wanis/study_work")
import real_phantom as rp

R2 = pathlib.Path("/home/wanis/study_work/study_v2/res2_slc90")
G6 = pathlib.Path("/home/wanis/study_work/study_v2/gate6_res4")

def load_case(cdir):
    with h5py.File(cdir / "recon.h5", "r") as f:
        grp = f[list(f.keys())[0]]
        mag = np.squeeze(grp["image_1/data"][()]).astype(float).T  # ORIENT = T
        ph  = np.squeeze(grp["image_2/data"][()]).astype(float).T
    np.save(cdir / "img.npy", mag.T)
    np.save(cdir / "phase.npy", ph.T)
    with h5py.File(cdir / "sample.h5", "r") as f:
        d = f["sample/data"][()]
    return mag, ph, d[..., 0] > 0, d[..., 4] / (2.0 * np.pi)

lab1 = rp.load_labels("/home/wanis/study_work/data/labels_std.npy")
_, lab110, info2 = rp.build(lab1, res=2, slice_mm=90, b0=7.0, fat_ppm=0.0, chi_on=False, cavity=True, deterministic=True)
cx_pre, cy_pre, _ = info2["cavity_centre_vox"]
# Pre-fit2d shape for res=2: lab1[::2,::2,::2] has shape (91, 109, 91); fit2d to 110x110 offsets:
ox0 = (110 - 91) // 2  # 9
oy0 = (110 - 109) // 2 # 0
cx110, cy110 = cx_pre + ox0, cy_pre + oy0

ref2, _, head110, _      = load_case(R2 / "ref_2mm")
cs2,  _, _,       df_cs2 = load_case(R2 / "cs_2mm")
chi2, _, _,       df_ch2 = load_case(R2 / "chi_f0_2mm")
both2,_, _,       df_bo2 = load_case(R2 / "cs_chi_f0_2mm")

brain110 = np.isin(lab110, [1, 2, 3, 8])
fat110   = lab110 == 4
nf110    = binary_dilation(fat110, iterations=6)          # <= 12 mm at 2 mm/vox
far110   = head110 & (~binary_dilation(fat110, iterations=10))
X, Y = np.ogrid[:110, :110]
dcav = np.sqrt((X - cx110)**2 + (Y - cy110)**2) * 2.0     # mm
peri_cav110 = (dcav <= 24.0) & head110
brain_deep110 = brain110 & (dcav > 28.0)
core20_110 = brain110 & (np.abs(df_ch2) < 20.0) & (dcav > 28.0)
core10_110 = brain110 & (np.abs(df_ch2) < 10.0) & (dcav > 28.0)

def up2(m): return zoom(m.astype(float), 2.0, order=0) > 0.5
def blk2(a): return a.reshape(110, 2, 110, 2).mean(axis=(1, 3))
def rl2(a, b, m=None):
    return float(np.linalg.norm(a - b) / np.linalg.norm(b)) if m is None else float(np.linalg.norm(a[m] - b[m]) / np.linalg.norm(b[m]))

print(f"2 mm cavity centre in 110x110: ({cx110}, {cy110}); ROIs: head={head110.sum()}, brain={brain110.sum()}, "
      f"fat={fat110.sum()}, near_fat={nf110.sum()}, peri_cav={peri_cav110.sum()}, core10={core10_110.sum()}")

rows = []
r110 = blk2(ref2)
for name, im, df in [
    ("ref_2mm",       ref2,  np.full((110, 110), 0.1)),
    ("cs_2mm",        cs2,   df_cs2),
    ("chi_f0_2mm",    chi2,  df_ch2),
    ("cs_chi_f0_2mm", both2, df_bo2),
]:
    im110 = blk2(im)
    rows.append({
        "case": name,
        "brain_df_med_hz": float(np.median(df[brain110])),
        "brain_df_std_hz": float(df[brain110].std()),
        "glob_220": rl2(im, ref2),
        "fat_220": rl2(im, ref2, up2(fat110)),
        "near_fat_220": rl2(im, ref2, up2(nf110)),
        "peri_cav_220": rl2(im, ref2, up2(peri_cav110)),
        "brain_deep_220": rl2(im, ref2, up2(brain_deep110)),
        "core20_220": rl2(im, ref2, up2(core20_110)),
        "core10_220": rl2(im, ref2, up2(core10_110)),
        "far_int_220": rl2(im, ref2, up2(far110)),
        "ssim_220": float(ssim(ref2, im, data_range=ref2.max())),
        "psnr_220": float("inf") if name == "ref_2mm" else float(psnr(ref2, im, data_range=ref2.max())),
        "l2_ratio_220": float(np.linalg.norm(im) / np.linalg.norm(ref2)),
        "glob_110": rl2(im110, r110),
        "fat_110": rl2(im110, r110, fat110),
        "near_fat_110": rl2(im110, r110, nf110),
        "peri_cav_110": rl2(im110, r110, peri_cav110),
        "brain_deep_110": rl2(im110, r110, brain_deep110),
        "core20_110": rl2(im110, r110, core20_110),
        "core10_110": rl2(im110, r110, core10_110),
        "far_int_110": rl2(im110, r110, far110),
        "ssim_110": float(ssim(r110, im110, data_range=r110.max())),
        "fat_mean_ratio_110": float(im110[fat110].mean() / r110[fat110].mean()),
    })

df2 = pd.DataFrame(rows)
df2.to_csv(R2 / "res2_metrics.csv", index=False)

# Interaction check at 2 mm
marg_cs_220 = rl2(both2, chi2)  # ||both - chi|| / ||chi||
marg_cs_ref = float(np.linalg.norm(both2 - chi2) / np.linalg.norm(ref2))
nl_220 = float(np.linalg.norm((both2 - ref2) - ((cs2 - ref2) + (chi2 - ref2))) / np.linalg.norm(both2 - ref2))
nl_110 = float(np.linalg.norm((blk2(both2) - r110) - ((blk2(cs2) - r110) + (blk2(chi2) - r110))) / np.linalg.norm(blk2(both2) - r110))

print("\n=== 2 mm METRICS (220x220 aligned, ORIENT=T) ===")
print(df2[["case", "glob_220", "fat_220", "near_fat_220", "peri_cav_220", "brain_deep_220", "core10_220", "ssim_220", "l2_ratio_220"]].to_string(index=False))
print("\n=== 2 mm METRICS (110x110 2x2 block-averaged, ORIENT=T) ===")
print(df2[["case", "glob_110", "fat_110", "near_fat_110", "peri_cav_110", "brain_deep_110", "core10_110", "ssim_110", "fat_mean_ratio_110"]].to_string(index=False))
print(f"\n2 mm interaction: ||cs_chi_f0 - chi_f0|| / ||ref_2mm|| = {marg_cs_ref:.4%} (vs cs_2mm={rows[1]['glob_220']:.4%}), mag nonlin 220={nl_220:.4%}, 110={nl_110:.4%}")

# 4 mm vs 2 mm convergence table
g6_df = pd.read_csv(G6 / "gate6ac_metrics.csv")
conv_rows = []
pairs = [
    ("cs (nn)",    "cs_reg (18)", "cs_2mm"),
    ("chi_f0",     "chi_f0",      "chi_f0_2mm"),
    ("cs_chi_f0",  "cs_chi_f0",   "cs_chi_f0_2mm"),
]
for lbl, k4, k2 in pairs:
    r4 = g6_df[g6_df["case"] == k4].iloc[0]
    r2 = df2[df2["case"] == k2].iloc[0]
    conv_rows.append({
        "case": lbl,
        "4mm_glob_220": r4["glob_220"], "2mm_glob_220": r2["glob_220"],
        "4mm_glob_blk": r4["glob_55"],  "2mm_glob_blk": r2["glob_110"],
        "4mm_fat_220":  r4["fat18_220"],"2mm_fat_220":  r2["fat_220"],
        "4mm_cav_blk":  r4["peri_cav_55"], "2mm_cav_blk": r2["peri_cav_110"],
        "4mm_deep_blk": r4["brain_deep_55"], "2mm_deep_blk": r2["brain_deep_110"],
        "4mm_core10_blk": r4["core10_55"], "2mm_core10_blk": r2["core10_110"],
        "4mm_ssim_blk": r4["ssim_55"], "2mm_ssim_blk": r2["ssim_110"],
    })
df_conv = pd.DataFrame(conv_rows)
df_conv.to_csv(R2 / "res2_vs_res4_convergence.csv", index=False)
print("\n=== 4 mm (55x55 blk) vs 2 mm (110x110 blk) CONVERGENCE ===")
print(df_conv.to_string(index=False))

# Figure 1: 2 mm 3x4 comparison (110x110 blk)
fig, ax = plt.subplots(3, 4, figsize=(15.5, 11.5))
cases_2 = [("ref_2mm", ref2, np.full((110,110), 0.1)), ("cs_2mm", cs2, df_cs2), ("chi_f0_2mm", chi2, df_ch2), ("cs_chi_f0_2mm", both2, df_bo2)]
dmax110 = max(np.max(np.abs(blk2(im) - r110)) for _, im, _ in cases_2)
for i, (nm, im, df) in enumerate(cases_2):
    im110 = blk2(im)
    im0 = ax[0, i].imshow(df.T, origin="lower", cmap="RdBu_r", vmin=-1100, vmax=1100)
    ax[0, i].set_title(f"{nm}: $\\Delta f$ [{df[head110].min():.0f}, {df[head110].max():.0f}] Hz", fontsize=9.5)
    if i == 3: plt.colorbar(im0, ax=ax[0, i], fraction=0.046, label="Hz")
    ax[1, i].imshow(im110.T, origin="lower", cmap="gray", vmin=0, vmax=r110.max())
    ax[1, i].set_title(f"{nm} (110x110 blk)\nSSIM_110={rows[i]['ssim_110']:.4f}", fontsize=9.5)
    im2 = ax[2, i].imshow((im110 - r110).T, origin="lower", cmap="RdBu_r", vmin=-dmax110, vmax=dmax110)
    ax[2, i].set_title(f"{nm} - ref_2mm\nglob={rows[i]['glob_110']:.1%}, fat={rows[i]['fat_110']:.1%}, cav={rows[i]['peri_cav_110']:.1%}", fontsize=9)
    if i == 3: plt.colorbar(im2, ax=ax[2, i], fraction=0.046)
for a in ax.ravel(): a.axis("off")
plt.suptitle("2 mm Study (6,943 spins, 78 fat voxels, f0-centred, deterministic, ORIENT=T)", fontsize=12.5, y=0.99)
plt.tight_layout()
plt.savefig(R2 / "res2_compare_110.png", dpi=140)
plt.close()

# Figure 2: 4 mm vs 2 mm side-by-side visual convergence
def blk4(a): return a.reshape(55, 4, 55, 4).mean(axis=(1, 3))
ref4, _, _, _ = load_case(G6 / "ref_reg")
cs4,  _, _, _ = load_case(G6 / "cs_reg")
chi4, _, _, _ = load_case(G6 / "chi_f0")
both4,_, _, _ = load_case(G6 / "cs_chi_f0")
r55 = blk4(ref4)

fig, ax = plt.subplots(2, 4, figsize=(15.5, 7.8))
for i, (nm, im55) in enumerate([("4 mm ref_reg", r55), ("4 mm cs (18 fat)", blk4(cs4)), ("4 mm chi_f0", blk4(chi4)), ("4 mm cs_chi_f0", blk4(both4))]):
    ax[0, i].imshow(im55.T, origin="lower", cmap="gray", vmin=0, vmax=r55.max())
    ax[0, i].set_title(nm, fontsize=10)
for i, (nm, im110) in enumerate([("2 mm ref_2mm", r110), ("2 mm cs_2mm (78 fat)", blk2(cs2)), ("2 mm chi_f0_2mm", blk2(chi2)), ("2 mm cs_chi_f0_2mm", blk2(both2))]):
    ax[1, i].imshow(im110.T, origin="lower", cmap="gray", vmin=0, vmax=r110.max())
    ax[1, i].set_title(nm, fontsize=10)
for a in ax.ravel(): a.axis("off")
plt.suptitle("Resolution Convergence: 4 mm (55x55 blk, 1,745 spins) vs 2 mm (110x110 blk, 6,943 spins)", fontsize=12.5, y=0.99)
plt.tight_layout()
plt.savefig(R2 / "res2_vs_res4_convergence.png", dpi=140)
plt.close()

(R2 / "res2_summary.json").write_text(json.dumps({
    "metrics_2mm": rows,
    "convergence_4mm_vs_2mm": conv_rows,
    "interaction_2mm": {"marg_cs_on_f0_220": marg_cs_ref, "nonlin_mag_220": nl_220, "nonlin_mag_110": nl_110},
}, indent=2))
print("\nSaved figures and CSVs in:", R2)
