#!/usr/bin/env python3
"""Gate 6 unified quantitative analysis (6a f0/linear shimming, 6b 18 vs 39 fat voxels, 6c f0-centred cs_chi)."""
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

G5 = pathlib.Path("/home/wanis/study_work/study_v2/res4_det_nn")
G6 = pathlib.Path("/home/wanis/study_work/study_v2/gate6_res4")

def load_case(cdir):
    with h5py.File(cdir / "recon.h5", "r") as f:
        grp = f[list(f.keys())[0]]
        mag = np.squeeze(grp["image_1/data"][()]).astype(float).T  # ORIENT = T
        ph  = np.squeeze(grp["image_2/data"][()]).astype(float).T
    with h5py.File(cdir / "sample.h5", "r") as f:
        d = f["sample/data"][()]
    return mag, ph, d[..., 0] > 0, d[..., 4] / (2.0 * np.pi)

# Build 55x55 label map for exact tissue ROIs
lab1 = rp.load_labels("/home/wanis/study_work/data/labels_std.npy")
_, lab55_nn, _ = rp.build(lab1, res=4, slice_mm=90, b0=7.0, fat_ppm=0.0, chi_on=False, cavity=True, deterministic=True)
_, lab55_fp, _ = rp.build(lab1, res=4, slice_mm=90, b0=7.0, fat_ppm=0.0, chi_on=False, cavity=True, deterministic=True, fat_preserve=True)

# Also compute exact 2 mm spin counts for the 2 mm proposal
d2, lab2, info2 = rp.build(lab1, res=2, slice_mm=90, b0=7.0, fat_ppm=3.5, chi_on=True, cavity=True, deterministic=True, shim="f0")
print(f"2 mm exact specs: grid={info2['n']}x{info2['n']}, spins={info2['spins']}, fat={info2['fat_voxels']}, "
      f"chi_f0+cs df=[{info2['dB_hz_range'][0]:.1f}, {info2['dB_hz_range'][1]:.1f}] Hz, shim_f0={info2.get('shim_f0_hz', 0):.2f} Hz\n")

# Load all cases
ref_reg, ph_ref, head55, _ = load_case(G6 / "ref_reg")
cs_reg,  ph_cs,  _,      df_cs  = load_case(G6 / "cs_reg")
chi_u,   ph_cu,  _,      df_cu  = load_case(G5 / "chi")
cs_cu,   ph_ccu, _,      df_ccu = load_case(G5 / "cs_chi")
chi_f0,  ph_f0,  _,      df_f0  = load_case(G6 / "chi_f0")
chi_sh,  ph_sh,  _,      df_sh  = load_case(G6 / "chi_shimmed")
cs_f0,   ph_cf0, _,      df_cf0 = load_case(G6 / "cs_chi_f0")
ref_fp,  _,      _,      _      = load_case(G6 / "ref_fp")
cs_fp,   _,      _,      df_fp  = load_case(G6 / "cs_fp")

# ROIs (55x55 and 220x220)
brain55 = np.isin(lab55_nn, [1, 2, 3, 8])
fat18   = lab55_nn == 4
fat39   = lab55_fp == 4
nf18    = binary_dilation(fat18, iterations=3)
nf39    = binary_dilation(fat39, iterations=3)
far18   = head55 & (~binary_dilation(fat18, iterations=5))
far39   = head55 & (~binary_dilation(fat39, iterations=5))
X, Y = np.ogrid[:55, :55]
dcav = np.sqrt((X - 27)**2 + (Y - 49)**2) * 4.0
peri_cav55 = (dcav <= 24.0) & head55
deep_g5_55 = head55 & (~binary_dilation(fat18, iterations=5)) & (dcav > 28.0)
brain_deep55 = brain55 & (dcav > 28.0)
core20_55  = brain55 & (np.abs(df_f0) < 20.0) & (dcav > 28.0)
core10_55  = brain55 & (np.abs(df_f0) < 10.0) & (dcav > 28.0)

def up4(m): return zoom(m.astype(float), 4.0, order=0) > 0.5
def blk(a): return a.reshape(55, 4, 55, 4).mean(axis=(1, 3))
def rl2(a, b, m=None):
    return float(np.linalg.norm(a - b) / np.linalg.norm(b)) if m is None else float(np.linalg.norm(a[m] - b[m]) / np.linalg.norm(b[m]))

# Table 1: Re-baselined Gate 5 + Gate 6a + Gate 6c (all vs ref_reg!)
rows_6ac = []
for name, im, df in [
    ("ref_reg",       ref_reg, np.full((55, 55), 0.1)),
    ("cs_reg (18)",   cs_reg,  df_cs),
    ("chi_uncentred", chi_u,   df_cu),
    ("cs_chi_uncent", cs_cu,   df_ccu),
    ("chi_f0",        chi_f0,  df_f0),
    ("chi_shimmed",   chi_sh,  df_sh),
    ("cs_chi_f0",     cs_f0,   df_cf0),
]:
    im55, r55 = blk(im), blk(ref_reg)
    rows_6ac.append({
        "case": name,
        "brain_df_med_hz": float(np.median(df[brain55])),
        "brain_df_std_hz": float(df[brain55].std()),
        "glob_220": rl2(im, ref_reg),
        "fat18_220": rl2(im, ref_reg, up4(fat18)),
        "near_fat18_220": rl2(im, ref_reg, up4(nf18)),
        "peri_cav_220": rl2(im, ref_reg, up4(peri_cav55)),
        "brain_deep_220": rl2(im, ref_reg, up4(brain_deep55)),
        "core20_220": rl2(im, ref_reg, up4(core20_55)),
        "core10_220": rl2(im, ref_reg, up4(core10_55)),
        "ssim_220": float(ssim(ref_reg, im, data_range=ref_reg.max())),
        "psnr_220": float("inf") if name == "ref_reg" else float(psnr(ref_reg, im, data_range=ref_reg.max())),
        "glob_55": rl2(im55, r55),
        "peri_cav_55": rl2(im55, r55, peri_cav55),
        "brain_deep_55": rl2(im55, r55, brain_deep55),
        "core10_55": rl2(im55, r55, core10_55),
        "ssim_55": float(ssim(r55, im55, data_range=r55.max())),
    })
df_6ac = pd.DataFrame(rows_6ac)
df_6ac.to_csv(G6 / "gate6ac_metrics.csv", index=False)

# Table 2: Gate 6b (18-voxel vs 39-voxel fat-preserve)
rows_6b = []
for name, im, rf, fm, nfm, fim in [
    ("cs_reg (18 fat, nn)", cs_reg, ref_reg, fat18, nf18, far18),
    ("cs_fp  (39 fat, fp)", cs_fp,  ref_fp,  fat39, nf39, far39),
]:
    im55, r55 = blk(im), blk(rf)
    rows_6b.append({
        "case": name,
        "n_fat_vox": int(fm.sum()),
        "fat_pct_head": float(fm.sum() / head55.sum()),
        "near_fat_vox": int(nfm.sum()),
        "glob_220": rl2(im, rf),
        "fat_220": rl2(im, rf, up4(fm)),
        "near_fat_220": rl2(im, rf, up4(nfm)),
        "far_int_220": rl2(im, rf, up4(fim)),
        "ssim_220": float(ssim(rf, im, data_range=rf.max())),
        "psnr_220": float(psnr(rf, im, data_range=rf.max())),
        "glob_55": rl2(im55, r55),
        "fat_55": rl2(im55, r55, fm),
        "near_fat_55": rl2(im55, r55, nfm),
        "far_int_55": rl2(im55, r55, fim),
        "fat_mean_ratio_55": float(im55[fm].mean() / r55[fm].mean()),
        "ssim_55": float(ssim(r55, im55, data_range=r55.max())),
    })
df_6b = pd.DataFrame(rows_6b)
df_6b.to_csv(G6 / "gate6b_fat_preserve_metrics.csv", index=False)

# Gate 6c additivity check (f0-centred: cs_chi_f0 vs cs_reg + chi_f0)
d_cs = cs_reg - ref_reg
d_f0 = chi_f0 - ref_reg
d_both = cs_f0 - ref_reg
nl_f0_220 = float(np.linalg.norm(d_both - (d_cs + d_f0)) / np.linalg.norm(d_both))
marg_cs_on_f0 = float(np.linalg.norm(cs_f0 - chi_f0) / np.linalg.norm(ref_reg))

print("=== GATE 6a & 6c METRICS (220x220 aligned vs ref_reg) ===")
print(df_6ac[["case", "brain_df_med_hz", "brain_df_std_hz", "glob_220", "fat18_220", "peri_cav_220", "brain_deep_220", "core20_220", "core10_220", "ssim_220"]].to_string(index=False))

print("\n=== GATE 6a & 6c METRICS (55x55 blk vs ref_reg) ===")
print(df_6ac[["case", "glob_55", "peri_cav_55", "brain_deep_55", "core10_55", "ssim_55"]].to_string(index=False))

print("\n=== GATE 6b METRICS (18-vox nn vs 39-vox fat-preserve) ===")
print(df_6b[["case", "n_fat_vox", "glob_220", "fat_220", "near_fat_220", "far_int_220", "ssim_220", "glob_55", "fat_55", "near_fat_55", "far_int_55", "fat_mean_ratio_55"]].to_string(index=False))

print(f"\n=== GATE 6c INTERACTION (f0-centred) ===")
print(f"  ||cs_chi_f0 - chi_f0|| / ||ref_reg|| = {marg_cs_on_f0:.4%} (vs ||cs_reg - ref_reg|| / ||ref_reg|| = {rl2(cs_reg, ref_reg):.4%})")
print(f"  Magnitude nonlinearity ||d_both - (d_cs + d_f0)|| / ||d_both|| = {nl_f0_220:.4%}")

# Figure: Gate 6b (18 vs 39 fat voxels) + Gate 6c (f0-centred cs_chi_f0)
fig, ax = plt.subplots(2, 4, figsize=(16, 8.2))
panels = [
    ("cs_reg - ref_reg (18 fat)", blk(cs_reg), blk(cs_reg) - blk(ref_reg), df_cs,
     f"glob={rows_6b[0]['glob_220']:.1%}, fat={rows_6b[0]['fat_220']:.1%}, nf={rows_6b[0]['near_fat_220']:.1%}"),
    ("cs_fp - ref_fp (39 fat)", blk(cs_fp), blk(cs_fp) - blk(ref_fp), df_fp,
     f"glob={rows_6b[1]['glob_220']:.1%}, fat={rows_6b[1]['fat_220']:.1%}, nf={rows_6b[1]['near_fat_220']:.1%}"),
    ("chi_f0 - ref_reg", blk(chi_f0), blk(chi_f0) - blk(ref_reg), df_f0,
     f"glob={rows_6ac[4]['glob_220']:.1%}, core10={rows_6ac[4]['core10_220']:.1%}, cav={rows_6ac[4]['peri_cav_220']:.1%}"),
    ("cs_chi_f0 - ref_reg", blk(cs_f0), blk(cs_f0) - blk(ref_reg), df_cf0,
     f"glob={rows_6ac[6]['glob_220']:.1%}, fat={rows_6ac[6]['fat18_220']:.1%}, cav={rows_6ac[6]['peri_cav_220']:.1%}"),
]
vmax = blk(ref_reg).max()
dmax = max(np.max(np.abs(p[2])) for p in panels)
for i, (title, im55, diff55, df, sub) in enumerate(panels):
    ax[0, i].imshow(im55.T, origin="lower", cmap="gray", vmin=0, vmax=vmax)
    ax[0, i].set_title(title.split(" - ")[0] + " (55x55 blk)", fontsize=10)
    im = ax[1, i].imshow(diff55.T, origin="lower", cmap="RdBu_r", vmin=-dmax, vmax=dmax)
    ax[1, i].set_title(f"{title}\n{sub}", fontsize=9)
    if i == 3:
        plt.colorbar(im, ax=ax[1, i], fraction=0.046)
for a in ax.ravel(): a.axis("off")
plt.suptitle("Gate 6b (18 vs 39 Fat Voxels) & Gate 6c (f0-Centred Combined cs_chi_f0), 4 mm det., ORIENT=T", fontsize=12, y=0.99)
plt.tight_layout()
plt.savefig(G6 / "gate6bc_comparison.png", dpi=140)
plt.close()

(G6 / "gate6_summary.json").write_text(json.dumps({
    "res2mm_specs": {
        "grid": [info2["n"], info2["n"]],
        "spins": info2["spins"],
        "fat_voxels_nn": info2["fat_voxels"],
        "shim_f0_hz": info2.get("shim_f0_hz"),
    },
    "gate6ac": rows_6ac,
    "gate6b": rows_6b,
    "gate6c_interaction": {
        "marg_cs_on_f0_220": marg_cs_on_f0,
        "nonlin_mag_f0_220": nl_f0_220,
    },
}, indent=2))
print("\nSaved gate6bc_comparison.png, gate6ac_metrics.csv, gate6b_fat_preserve_metrics.csv, gate6_summary.json")
