#!/usr/bin/env python3
"""Save standardized (R, A, S) BrainWeb label volume to data/labels_std.npy and render verification montage."""
import pathlib
import numpy as np
import nibabel as nib
from nibabel.orientations import io_orientation, apply_orientation
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SRC = pathlib.Path("/home/wanis/study_work/data/phantom_1.0mm_normal_crisp.mnc.gz")
DST = pathlib.Path("/home/wanis/study_work/data/labels_std.npy")
OUT = pathlib.Path("/home/wanis/study_work/logs/gate1_std_verify.png")

img = nib.load(str(SRC))
raw = np.squeeze(np.asarray(img.dataobj))
std = np.rint(apply_orientation(raw, io_orientation(img.affine))).astype(np.uint8)
assert std.shape == (181, 217, 181), f"Unexpected shape {std.shape}"
assert std.min() == 0 and std.max() == 9, f"Unexpected range {std.min()}..{std.max()}"
np.save(DST, std)

# Reload from disk and plot
loaded = np.load(DST)
print("Saved and reloaded:", DST, "shape=", loaded.shape, "dtype=", loaded.dtype, "unique=", np.unique(loaded))

fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
axes[0].imshow(loaded[:, :, 90].T, origin="lower", cmap="tab10", vmin=0, vmax=9)
axes[0].set_title("Axial z=90 (x=L->R, y=P->A)")
axes[0].set_xlabel("x (0->180)"); axes[0].set_ylabel("y (0->216)")

axes[1].imshow(loaded[:, 108, :].T, origin="lower", cmap="tab10", vmin=0, vmax=9)
axes[1].set_title("Coronal y=108 (x=L->R, z=I->S)")
axes[1].set_xlabel("x (0->180)"); axes[1].set_ylabel("z (0->180)")

axes[2].imshow(loaded[90, :, :].T, origin="lower", cmap="tab10", vmin=0, vmax=9)
axes[2].set_title("Sagittal x=90 (y=P->A, z=I->S)")
axes[2].set_xlabel("y (0->216)"); axes[2].set_ylabel("z (0->180)")

plt.tight_layout()
plt.savefig(OUT, dpi=130)
plt.close()
print("Saved verification image:", OUT)
