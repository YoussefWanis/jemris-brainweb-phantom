#!/usr/bin/env python3
"""Gate 8: Benchmark our simulations against the shipped paper datasets (slc30 & slc90)."""
import json, pathlib
import h5py
import numpy as np
import pandas as pd
from skimage.metrics import structural_similarity as ssim, peak_signal_noise_ratio as psnr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SHIP = pathlib.Path("/home/wanis/study_work/study_v2/gate8_shipped")
SHIP_RAW = pathlib.Path("/home/wanis/python-ismrmrd-reco/example_data/simu")
G6 = pathlib.Path("/home/wanis/study_work/study_v2/gate6_res4")
R2 = pathlib.Path("/home/wanis/study_work/study_v2/res2_slc90")

def load_mag(h5path):
    with h5py.File(h5path, "r") as f:
        grp = f[list(f.keys())[0]]
        mag = np.squeeze(grp["image_1/data"][()]).astype(float)
    return mag.T  # ORIENT = T

# Check shipped XML headers & raw data stats
print("=== Shipped raw ISMRMRD metadata summary ===")
for sl in [30, 90]:
    for c in ["clean", "CS", "Susc70Mhz"]:
        rawp = SHIP_RAW / f"signals_spiralout_{c}_slc{sl}.h5"
        with h5py.File(rawp, "r") as f:
            n_acq = len(f["dataset/data"])
            xml_str = f["dataset/xml"][0]
            if isinstance(xml_str, bytes):
                xml_str = xml_str.decode("utf-8", errors="replace")
            # Extract resonanceFrequencyHertz if present
            freq = "n/a"
            for line in xml_str.splitlines():
                if "resonanceFrequencyHertz" in line or "systemFieldStrength_T" in line:
                    freq = line.strip()
        print(f"  {c:10s}_slc{sl}: n_acq={n_acq}, {freq}")

# Load all 6 shipped reconstructed images
imgs = {}
rows = []
for sl in [30, 90]:
    ref = load_mag(SHIP / f"clean_slc{sl}.h5")
    imgs[(sl, "clean")] = ref
    roi = (ref / ref.max()) > 0.1
    for c in ["clean", "CS", "Susc70Mhz"]:
        im = load_mag(SHIP / f"{c}_slc{sl}.h5")
        imgs[(sl, c)] = im
        rel_l2_all = float(np.linalg.norm(im - ref) / np.linalg.norm(ref))
        rel_l2_roi = float(np.linalg.norm(im[roi] - ref[roi]) / np.linalg.norm(ref[roi]))
        a = im / ref.max()
        b = ref / ref.max()
        rmse_roi = float(np.sqrt(np.mean((a[roi] - b[roi]) ** 2)))
        s_val = float(ssim(b, a, data_range=1.0))
        p_val = float("inf") if c == "clean" else float(psnr(b, a, data_range=1.0))
        l2_ratio = float(np.linalg.norm(im) / np.linalg.norm(ref))
        sig_ratio_roi = float(im[roi].sum() / ref[roi].sum())
        rows.append({
            "dataset": f"shipped_{c}_slc{sl}",
            "slice": sl,
            "case": c,
            "relL2_all": rel_l2_all,
            "relL2_roi": rel_l2_roi,
            "rmse_roi": rmse_roi,
            "ssim": s_val,
            "psnr": p_val,
            "l2_ratio": l2_ratio,
            "sig_ratio_roi": sig_ratio_roi,
            "max_val": float(im.max()),
        })

# Check dihedral alignment between shipped clean_slc90 and our ref_2mm (and ref_reg 4 mm)
ref2 = load_mag(R2 / "ref_2mm/recon.h5")
ref4 = load_mag(G6 / "ref_reg/recon.h5")
ship90 = imgs[(90, "clean")]

TRANSFORMS = {
    "id":       lambda a: a,
    "rot90":    lambda a: np.rot90(a, 1),
    "rot180":   lambda a: np.rot90(a, 2),
    "rot270":   lambda a: np.rot90(a, 3),
    "fliplr":   lambda a: np.fliplr(a),
    "flipud":   lambda a: np.flipud(a),
    "T":        lambda a: a.T,
    "T_rot180": lambda a: np.rot90(a.T, 2),
}
# Compare on 2x2 block average (110x110) so ref_2mm grid matches smooth shipped image
ref2_110 = ref2.reshape(110, 2, 110, 2).mean(axis=(1, 3))
ship90_110 = ship90.reshape(110, 2, 110, 2).mean(axis=(1, 3))
corrs = sorted([(float(np.corrcoef(ref2_110.ravel(), fn(ship90_110).ravel())[0, 1]), nm) for nm, fn in TRANSFORMS.items()], reverse=True)
print("\nDihedral alignment: shipped clean_slc90 vs our ref_2mm (110x110 blk):")
for r, nm in corrs[:4]:
    print(f"  {nm:10s}: r = {r:+.5f}")
best_ship_t = corrs[0][1]

# Also append our 4 mm regularized Gate 6 cases (same ROI definition: ref/ref.max() > 0.1) for apples-to-apples table!
for label, cdir, rdir in [
    ("ours_4mm_cs18",  G6 / "cs_reg",      G6 / "ref_reg"),
    ("ours_4mm_cs39",  G6 / "cs_fp",       G6 / "ref_fp"),
    ("ours_4mm_chi_f0", G6 / "chi_f0",     G6 / "ref_reg"),
    ("ours_4mm_chi_sh", G6 / "chi_shimmed", G6 / "ref_reg"),
    ("ours_2mm_cs78",   R2 / "cs_2mm",     R2 / "ref_2mm"),
    ("ours_2mm_chi_f0", R2 / "chi_f0_2mm", R2 / "ref_2mm"),
]:
    rf = load_mag(rdir / "recon.h5")
    im = load_mag(cdir / "recon.h5")
    roi = (rf / rf.max()) > 0.1
    a, b = im / rf.max(), rf / rf.max()
    rows.append({
        "dataset": label + "_220",
        "slice": 90,
        "case": label,
        "relL2_all": float(np.linalg.norm(im - rf) / np.linalg.norm(rf)),
        "relL2_roi": float(np.linalg.norm(im[roi] - rf[roi]) / np.linalg.norm(rf[roi])),
        "rmse_roi": float(np.sqrt(np.mean((a[roi] - b[roi]) ** 2))),
        "ssim": float(ssim(b, a, data_range=1.0)),
        "psnr": float(psnr(b, a, data_range=1.0)),
        "l2_ratio": float(np.linalg.norm(im) / np.linalg.norm(rf)),
        "sig_ratio_roi": float(im[roi].sum() / rf[roi].sum()),
        "max_val": float(im.max()),
    })
    # Also add phantom-grid block-averaged row for 2 mm (110x110) and 4 mm (55x55)
    bstep = 2 if "2mm" in label else 4
    nblk = 220 // bstep
    rf_b = rf.reshape(nblk, bstep, nblk, bstep).mean(axis=(1, 3))
    im_b = im.reshape(nblk, bstep, nblk, bstep).mean(axis=(1, 3))
    roi_b = (rf_b / rf_b.max()) > 0.1
    ab, bb = im_b / rf_b.max(), rf_b / rf_b.max()
    rows.append({
        "dataset": label + f"_blk{nblk}",
        "slice": 90,
        "case": label,
        "relL2_all": float(np.linalg.norm(im_b - rf_b) / np.linalg.norm(rf_b)),
        "relL2_roi": float(np.linalg.norm(im_b[roi_b] - rf_b[roi_b]) / np.linalg.norm(rf_b[roi_b])),
        "rmse_roi": float(np.sqrt(np.mean((ab[roi_b] - bb[roi_b]) ** 2))),
        "ssim": float(ssim(bb, ab, data_range=1.0)),
        "psnr": float(psnr(bb, ab, data_range=1.0)),
        "l2_ratio": float(np.linalg.norm(im_b) / np.linalg.norm(rf_b)),
        "sig_ratio_roi": float(im_b[roi_b].sum() / rf_b[roi_b].sum()),
        "max_val": float(im_b.max()),
    })

df = pd.DataFrame(rows)
df.to_csv(SHIP / "gate8_metrics.csv", index=False)
print("\n=== GATE 8 BENCHMARK TABLE ===")
print(df[["dataset", "relL2_all", "relL2_roi", "rmse_roi", "ssim", "psnr", "l2_ratio", "sig_ratio_roi"]].to_string(index=False))

# Plot Gate 8 figure: Row 0 = shipped slc30, Row 1 = shipped slc90, Row 2 = ours 2 mm (110x110 blk), Row 3 = ours 4 mm (55x55 blk)
fig, ax = plt.subplots(4, 5, figsize=(18.5, 14.8))
tfn = TRANSFORMS[best_ship_t]

for r_idx, sl in enumerate([30, 90]):
    ref_s = tfn(imgs[(sl, "clean")])
    cs_s  = tfn(imgs[(sl, "CS")])
    su_s  = tfn(imgs[(sl, "Susc70Mhz")])
    vmax = ref_s.max()
    dmax = max(np.max(np.abs(cs_s - ref_s)), np.max(np.abs(su_s - ref_s)))
    r_cs = df[df["dataset"] == f"shipped_CS_slc{sl}"].iloc[0]
    r_su = df[df["dataset"] == f"shipped_Susc70Mhz_slc{sl}"].iloc[0]
    ax[r_idx, 0].imshow(ref_s.T, origin="lower", cmap="gray", vmin=0, vmax=vmax)
    ax[r_idx, 0].set_title(f"Shipped clean slc{sl}")
    ax[r_idx, 1].imshow(cs_s.T, origin="lower", cmap="gray", vmin=0, vmax=vmax)
    ax[r_idx, 1].set_title(f"Shipped CS slc{sl}\nSSIM={r_cs['ssim']:.3f}")
    ax[r_idx, 2].imshow(su_s.T, origin="lower", cmap="gray", vmin=0, vmax=vmax)
    ax[r_idx, 2].set_title(f"Shipped Susc70Mhz slc{sl}\nSSIM={r_su['ssim']:.3f}")
    ax[r_idx, 3].imshow((cs_s - ref_s).T, origin="lower", cmap="RdBu_r", vmin=-dmax, vmax=dmax)
    ax[r_idx, 3].set_title(f"Shipped CS - clean\nL2={r_cs['relL2_all']:.1%}")
    im = ax[r_idx, 4].imshow((su_s - ref_s).T, origin="lower", cmap="RdBu_r", vmin=-dmax, vmax=dmax)
    ax[r_idx, 4].set_title(f"Shipped Susc - clean\nL2={r_su['relL2_all']:.1%}")
    plt.colorbar(im, ax=ax[r_idx, 4], fraction=0.046)

# Row 2: our 2 mm block-avg (110x110)
def blk2(a): return a.reshape(110, 2, 110, 2).mean(axis=(1, 3))
r2_b = blk2(load_mag(R2 / "ref_2mm/recon.h5"))
cs2_b = blk2(load_mag(R2 / "cs_2mm/recon.h5"))
chi2_b = blk2(load_mag(R2 / "chi_f0_2mm/recon.h5"))
dmax2 = max(np.max(np.abs(cs2_b - r2_b)), np.max(np.abs(chi2_b - r2_b)))
ax[2, 0].imshow(r2_b.T, origin="lower", cmap="gray", vmin=0, vmax=r2_b.max())
ax[2, 0].set_title("Ours 2 mm ref_2mm (110x110)")
ax[2, 1].imshow(cs2_b.T, origin="lower", cmap="gray", vmin=0, vmax=r2_b.max())
ax[2, 1].set_title("Ours 2 mm cs_2mm (78 fat)\nSSIM_110=0.956")
ax[2, 2].imshow(chi2_b.T, origin="lower", cmap="gray", vmin=0, vmax=r2_b.max())
ax[2, 2].set_title("Ours 2 mm chi_f0_2mm\nSSIM_110=0.643")
ax[2, 3].imshow((cs2_b - r2_b).T, origin="lower", cmap="RdBu_r", vmin=-dmax2, vmax=dmax2)
ax[2, 3].set_title("Ours 2 mm cs - ref\nL2_110=6.2% (220: 8.4%)")
im2 = ax[2, 4].imshow((chi2_b - r2_b).T, origin="lower", cmap="RdBu_r", vmin=-dmax2, vmax=dmax2)
ax[2, 4].set_title("Ours 2 mm chi_f0 - ref\nL2_110=32.1%")
plt.colorbar(im2, ax=ax[2, 4], fraction=0.046)

# Row 3: our 4 mm block-avg (55x55)
def blk(a): return a.reshape(55, 4, 55, 4).mean(axis=(1, 3))
r4_b = blk(load_mag(G6 / "ref_reg/recon.h5"))
rfp_b = blk(load_mag(G6 / "ref_fp/recon.h5"))
csfp_b = blk(load_mag(G6 / "cs_fp/recon.h5"))
chif0_b = blk(load_mag(G6 / "chi_f0/recon.h5"))
dmax4 = max(np.max(np.abs(csfp_b - rfp_b)), np.max(np.abs(chif0_b - r4_b)))
ax[3, 0].imshow(r4_b.T, origin="lower", cmap="gray", vmin=0, vmax=r4_b.max())
ax[3, 0].set_title("Ours 4 mm ref_reg (55x55)")
ax[3, 1].imshow(csfp_b.T, origin="lower", cmap="gray", vmin=0, vmax=r4_b.max())
ax[3, 1].set_title("Ours 4 mm cs_fp (39 fat)\nSSIM_55=0.954")
ax[3, 2].imshow(chif0_b.T, origin="lower", cmap="gray", vmin=0, vmax=r4_b.max())
ax[3, 2].set_title("Ours 4 mm chi_f0\nSSIM_55=0.740")
ax[3, 3].imshow((csfp_b - rfp_b).T, origin="lower", cmap="RdBu_r", vmin=-dmax4, vmax=dmax4)
ax[3, 3].set_title("Ours 4 mm cs_fp - ref_fp\nL2_55=9.8% (220: 13.9%)")
im4 = ax[3, 4].imshow((chif0_b - r4_b).T, origin="lower", cmap="RdBu_r", vmin=-dmax4, vmax=dmax4)
ax[3, 4].set_title("Ours 4 mm chi_f0 - ref_reg\nL2_55=36.3%")
plt.colorbar(im4, ax=ax[3, 4], fraction=0.046)

for a in ax.ravel(): a.axis("off")
plt.suptitle(f"Gate 8 Benchmark: Shipped Paper (1 mm) vs Ours 2 mm (110x110 blk) vs Ours 4 mm (55x55 blk)", fontsize=13, y=0.992)
plt.tight_layout()
plt.savefig(SHIP / "gate8_shipped_benchmark.png", dpi=140)
plt.close()
print("\nSaved:", SHIP / "gate8_shipped_benchmark.png")
