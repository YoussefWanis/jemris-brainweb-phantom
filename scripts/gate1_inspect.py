#!/usr/bin/env python3
"""Gate 1: Inspect BrainWeb label volume format, shape, histogram, affine, and orientation."""
import pathlib
import numpy as np
import nibabel as nib
from nibabel.orientations import io_orientation, aff2axcodes, apply_orientation
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SRC = pathlib.Path("/home/wanis/study_work/data/phantom_1.0mm_normal_crisp.mnc.gz")
OUT_DIR = pathlib.Path("/home/wanis/study_work/logs")
OUT_DIR.mkdir(parents=True, exist_ok=True)

img = nib.load(str(SRC))
raw = np.squeeze(np.asarray(img.dataobj))
print("File:", SRC)
print("Class:", type(img).__name__)
print("Raw shape:", raw.shape, "dtype:", raw.dtype)
print("Header zooms:", img.header.get_zooms())
print("Affine:\n", img.affine)
print("Affine axcodes:", aff2axcodes(img.affine))
ornt = io_orientation(img.affine)
print("io_orientation:\n", ornt)

reor = apply_orientation(raw, ornt)
print("After apply_orientation(raw, io_orientation(affine)) shape:", reor.shape)

# Check integer labels
raw_int = np.rint(raw).astype(int)
max_diff = np.max(np.abs(raw - raw_int))
print("Max |raw - rint(raw)|:", max_diff)
vals, cnts = np.unique(raw_int, return_counts=True)
NAMES = {
    0: "background", 1: "CSF", 2: "GM", 3: "WM", 4: "fat",
    5: "muscle/skin", 6: "skin", 7: "skull", 8: "glial", 9: "connective"
}
print("\nLabel histogram (total voxels =", raw_int.size, "):")
for v, c in zip(vals, cnts):
    print(f"  {v:2d} ({NAMES.get(int(v), 'unknown'):11s}): {c:9d} ({100.0*c/raw_int.size:6.2f}%)")


def save_montage(vol, title, out_path):
    """Plot 3 orthogonal planes with explicit axis index coordinates (origin='lower').
    vol has axes (0, 1, 2):
      - Plane (0, 1) at 3 slices of axis 2: horiz = axis 0, vert = axis 1
      - Plane (0, 2) at 3 slices of axis 1: horiz = axis 0, vert = axis 2
      - Plane (1, 2) at 3 slices of axis 0: horiz = axis 1, vert = axis 2
    """
    fig, axes = plt.subplots(3, 3, figsize=(13, 12))
    fig.suptitle(f"{title} — shape={vol.shape}", fontsize=13)
    s0, s1, s2 = vol.shape
    # Row 0: fixed axis 2 (slices at 30%, 50%, 70%)
    for j, frac in enumerate([0.3, 0.5, 0.7]):
        idx = int(s2 * frac)
        ax = axes[0, j]
        ax.imshow(vol[:, :, idx].T, origin="lower", cmap="tab10", vmin=0, vmax=9)
        ax.set_title(f"axis2 = {idx}/{s2-1}")
        ax.set_xlabel("axis 0 (0 -> max)")
        ax.set_ylabel("axis 1 (0 -> max)")
    # Row 1: fixed axis 1
    for j, frac in enumerate([0.3, 0.5, 0.7]):
        idx = int(s1 * frac)
        ax = axes[1, j]
        ax.imshow(vol[:, idx, :].T, origin="lower", cmap="tab10", vmin=0, vmax=9)
        ax.set_title(f"axis1 = {idx}/{s1-1}")
        ax.set_xlabel("axis 0 (0 -> max)")
        ax.set_ylabel("axis 2 (0 -> max)")
    # Row 2: fixed axis 0
    for j, frac in enumerate([0.3, 0.5, 0.7]):
        idx = int(s0 * frac)
        ax = axes[2, j]
        ax.imshow(vol[idx, :, :].T, origin="lower", cmap="tab10", vmin=0, vmax=9)
        ax.set_title(f"axis0 = {idx}/{s0-1}")
        ax.set_xlabel("axis 1 (0 -> max)")
        ax.set_ylabel("axis 2 (0 -> max)")
    plt.tight_layout()
    plt.savefig(out_path, dpi=130)
    plt.close()
    print("Saved:", out_path)


save_montage(raw_int, "RAW MINC array", OUT_DIR / "gate1_raw_montage.png")
save_montage(np.rint(reor).astype(int), "After nibabel apply_orientation(io_orientation)", OUT_DIR / "gate1_reor_montage.png")
