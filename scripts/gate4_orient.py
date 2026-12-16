#!/usr/bin/env python3
"""Gate 4: Determine the exact dihedral orientation transform (ORIENT) aligning reconstructed images to the phantom M0 grid."""
import json, pathlib, sys
import numpy as np
import h5py
from scipy.ndimage import zoom
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CASE_DIR = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("/home/wanis/study_work/study_v2/res4_slc90/ref")
OUT_JSON = pathlib.Path("/home/wanis/study_work/study_v2/orient.json")
OUT_PNG = pathlib.Path("/home/wanis/study_work/logs/gate4_orient_check.png")

# Load phantom M0 (stored as (Nx, Ny) in sample.h5 where axis 0 = x (L->R), axis 1 = y (P->A))
with h5py.File(CASE_DIR / "sample.h5", "r") as f:
    m0 = f["sample/data"][..., 0].astype(float)
    res = float(f["sample/resolution"][0, 0])

# Load reconstructed magnitude (and check all 4 images in recon.h5)
with h5py.File(CASE_DIR / "recon.h5", "r") as f:
    grp_name = list(f.keys())[0]
    grp = f[grp_name]
    print(f"recon.h5 group: {grp_name}, keys: {sorted(grp.keys())}")
    for k in sorted(grp.keys()):
        if k.startswith("image_"):
            arr = grp[f"{k}/data"][()]
            print(f"  {k}: shape={arr.shape}, dtype={arr.dtype}, min={arr.min():.6g}, max={arr.max():.6g}")
    mag = np.squeeze(grp["image_1/data"][()]).astype(float)
    ph = np.squeeze(grp["image_2/data"][()]).astype(float)

print(f"\nPhantom M0 shape: {m0.shape}, Recon mag shape: {mag.shape}")
# Resample M0 to recon image grid (order=1 bilinear to avoid ringing, keep same (x, y) axis convention as m0)
scale = (mag.shape[0] / m0.shape[0], mag.shape[1] / m0.shape[1])
m0_up = zoom(m0, scale, order=1)
assert m0_up.shape == mag.shape

# Define the 8 dihedral transforms applied to `mag` to align it to `m0_up` (which has axis0=x(L->R), axis1=y(P->A)):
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

# Compute Pearson correlation over all pixels AND over the head support union
scores = []
m0_flat = m0_up.ravel()
m0_z = (m0_flat - m0_flat.mean()) / (m0_flat.std() + 1e-12)

# Also compute cavity-asymmetry-focused check (anterior half vs posterior half) to break approximate L-R/A-P symmetries!
# Notice head is nearly L-R symmetric (though brain has slight L-R asymmetry) and strongly A-P asymmetric (cavity is anterior!).
for name, fn in TRANSFORMS.items():
    img_t = fn(mag)
    f_flat = img_t.ravel()
    f_z = (f_flat - f_flat.mean()) / (f_flat.std() + 1e-12)
    corr_all = float(np.mean(m0_z * f_z))
    # Also correlation inside the anterior cavity bounding box (top 25% of y)
    ant_m0 = m0_up[:, int(0.75 * m0_up.shape[1]):].ravel()
    ant_im = img_t[:, int(0.75 * img_t.shape[1]):].ravel()
    corr_ant = float(np.corrcoef(ant_m0, ant_im)[0, 1])
    scores.append((corr_all, corr_ant, name))

scores.sort(reverse=True)
print("\nDihedral transform correlations (aligned_mag vs m0_up):")
for corr_all, corr_ant, name in scores:
    print(f"  {name:10s}: r_all = {corr_all:+.5f}, r_anterior = {corr_ant:+.5f}")

best_r, best_ant, best_name = scores[0]
second_r, second_ant, second_name = scores[1]
margin = best_r - second_r
print(f"\nBest transform: {best_name} (r_all={best_r:.5f}, r_ant={best_ant:.5f})")
print(f"Runner-up:      {second_name} (r_all={second_r:.5f}, r_ant={second_ant:.5f}, margin={margin:.5f})")

# Note: because human head is nearly L-R symmetric (mirror across x), check if runner-up is the L-R mirror of best!
# Let's verify using the anatomical L-R asymmetry AND save a visual figure of top 4 candidates vs M0!
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
OUT_JSON.write_text(json.dumps({
    "orient": best_name,
    "r_all": best_r,
    "r_anterior": best_ant,
    "runner_up": second_name,
    "runner_up_r_all": second_r,
    "margin": margin,
    "all_scores": [{"name": n, "r_all": r, "r_ant": ra} for r, ra, n in scores],
}, indent=2))
print("Saved:", OUT_JSON)

# Plot phantom M0 (displayed as .T with origin='lower' so x=L->R horiz, y=P->A vert) alongside top 4 aligned candidates
fig, axes = plt.subplots(2, 3, figsize=(13, 8.5))
axes[0, 0].imshow(m0_up.T, origin="lower", cmap="gray")
axes[0, 0].set_title("Phantom M0 (upsampled 220x220)\n(x=L->R horiz, y=P->A vert)")
axes[0, 1].imshow(mag.T, origin="lower", cmap="gray")
axes[0, 1].set_title("RAW recon image_1 (.T, origin='lower')")

best_aligned = TRANSFORMS[best_name](mag)
overlay = np.zeros((*m0_up.T.shape, 3))
overlay[..., 0] = m0_up.T / (m0_up.max() + 1e-12)
overlay[..., 1] = best_aligned.T / (best_aligned.max() + 1e-12)
axes[0, 2].imshow(overlay, origin="lower")
axes[0, 2].set_title(f"RGB overlay: R=M0, G=best({best_name})\nr_all={best_r:.4f}, r_ant={best_ant:.4f}")

for idx in range(3):
    r_val, ra_val, nm = scores[idx]
    im_t = TRANSFORMS[nm](mag)
    axes[1, idx].imshow(im_t.T, origin="lower", cmap="gray")
    axes[1, idx].set_title(f"#{idx+1}: {nm}\nr_all={r_val:.4f}, r_ant={ra_val:.4f}")

for ax in axes.ravel():
    ax.axis("off")
plt.tight_layout()
plt.savefig(OUT_PNG, dpi=130)
plt.close()
print("Saved:", OUT_PNG)
