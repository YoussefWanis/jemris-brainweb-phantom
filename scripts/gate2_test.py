#!/usr/bin/env python3
"""Gate 2: (a) Dipole-field sphere physics test, (b) Reference & CS+chi 4 mm phantom verification."""
import pathlib, sys
import numpy as np

sys.path.insert(0, "/home/wanis/study_work")
import real_phantom as rp

print("=== Gate 2(a): Dipole-field sphere physics test ===")
N = 96
res = 1.0  # mm
R = 12.0   # voxel radius (mm)
c = N // 2
X, Y, Z = np.ogrid[:N, :N, :N]
dist = np.sqrt((X - c)**2 + (Y - c)**2 + (Z - c)**2)
lab_sphere = np.zeros((N, N, N), dtype=int)
lab_sphere[dist <= R] = 1  # CSF (-9.0 ppm) in air (+0.4 ppm)

b0 = 7.0
dchi = rp.TISSUE[1][5] - rp.TISSUE[0][5]  # -9.0 - 0.4 = -9.4 ppm
dchi_hz = dchi * rp.GAMMA * b0            # Hz
print(f"Sphere R={R} mm in {N}^3 grid, label 1 in 0: dchi = {dchi:.2f} ppm -> dchi*gamma*B0 = {dchi_hz:.2f} Hz")

df = rp.susceptibility_field_hz(lab_sphere, res, b0)

# 1. Interior check (avoiding boundary voxels: r <= R - 2)
interior = df[dist <= R - 2]
print(f"Interior (r <= {R-2:.0f} mm, n={interior.size}): mean={interior.mean():.3f} Hz, std={interior.std():.3f} Hz, max|df|={np.max(np.abs(interior)):.3f} Hz")
print(f"  Interior mean / |dchi_hz| = {abs(interior.mean()) / abs(dchi_hz):.4%}")

# 2. Polar axis (along B0 = z axis, x=c, y=c, r in [1.5R, 2.5R])
print("\nPolar axis (along B0 = z):")
polar_errs = []
for dz in range(int(np.ceil(1.5 * R)), int(np.floor(2.5 * R)) + 1, 2):
    r = float(dz)
    theory = (2.0 / 3.0) * dchi_hz * (R / r)**3
    num_pos = df[c, c, c + dz]
    num_neg = df[c, c, c - dz]
    num = 0.5 * (num_pos + num_neg)
    rel_err = abs(num - theory) / abs(theory)
    polar_errs.append(rel_err)
    print(f"  r={r:4.1f} ({r/R:.2f}R): num={num:+9.2f} Hz (pos={num_pos:+8.2f}, neg={num_neg:+8.2f}), theory={theory:+9.2f} Hz, rel_err={rel_err:6.2%}")

# 3. Equatorial plane (along x axis, y=c, z=c, r in [1.5R, 2.5R])
print("\nEquatorial plane (along x, perp to B0):")
eq_errs = []
for dx in range(int(np.ceil(1.5 * R)), int(np.floor(2.5 * R)) + 1, 2):
    r = float(dx)
    theory = -(1.0 / 3.0) * dchi_hz * (R / r)**3
    num_pos = df[c + dx, c, c]
    num_neg = df[c - dx, c, c]
    num = 0.5 * (num_pos + num_neg)
    rel_err = abs(num - theory) / abs(theory)
    eq_errs.append(rel_err)
    print(f"  r={r:4.1f} ({r/R:.2f}R): num={num:+9.2f} Hz (pos={num_pos:+8.2f}, neg={num_neg:+8.2f}), theory={theory:+9.2f} Hz, rel_err={rel_err:6.2%}")

max_polar_err = max(polar_errs)
max_eq_err = max(eq_errs)
print(f"\nMax relative error: polar={max_polar_err:.2%}, equatorial={max_eq_err:.2%}")
assert abs(interior.mean()) / abs(dchi_hz) < 0.02, "Interior shift too large!"
assert max_polar_err < 0.15 and max_eq_err < 0.15, "Dipole field error > 15%!"
print("Gate 2(a) PHYSICS CHECK: PASS")

print("\n=== Gate 2(b): 4 mm slice 90 phantom checks ===")
lab = rp.load_labels("/home/wanis/study_work/data/labels_std.npy")
out_dir = pathlib.Path("/home/wanis/study_work/logs/gate2_check")
out_dir.mkdir(parents=True, exist_ok=True)

# Ref with cavity
data_ref, lab_ref, info_ref = rp.build(lab, res=4, slice_mm=90, b0=7.0, fat_ppm=0.0, chi_on=False, cavity=True)
rp.preview(out_dir / "phantom_ref.png", data_ref, lab_ref)
print("REF (4 mm, slc 90, cavity):", info_ref, "shape:", data_ref.shape, "NaN:", np.isnan(data_ref).any())
assert data_ref.shape == (55, 55, 5)
assert info_ref["n"] * 4 == 220
assert not np.isnan(data_ref).any()

# CS check (--fat-ppm 3.5)
data_cs, lab_cs, info_cs = rp.build(lab, res=4, slice_mm=90, b0=7.0, fat_ppm=3.5, chi_on=False, cavity=True)
fat_mask = (lab_cs == rp.FAT_LABEL)
fat_hz = data_cs[fat_mask, 4] / rp.HZ2RADS
print(f"CS  (4 mm, slc 90, cavity, fat=3.5 ppm): fat voxels={fat_mask.sum()}, unique fat Hz={np.unique(np.round(fat_hz, 3))}")
expected_fat_hz = -3.5 * rp.GAMMA * 7.0
print(f"  Expected fat Hz = {expected_fat_hz:.3f} Hz (diff={np.max(np.abs(fat_hz - expected_fat_hz)):.6f})")
assert fat_mask.sum() > 0
assert np.allclose(fat_hz, expected_fat_hz, atol=1e-3)

# Chi + CS preview (to see cavity, fat ring, and field map together!)
data_both, lab_both, info_both = rp.build(lab, res=4, slice_mm=90, b0=7.0, fat_ppm=3.5, chi_on=True, cavity=True)
rp.preview(out_dir / "phantom_cs_chi.png", data_both, lab_both)
print("CS+CHI (4 mm, slc 90, cavity):", info_both, "NaN:", np.isnan(data_both).any())
assert not np.isnan(data_both).any()

# Also Chi only preview
data_chi, lab_chi, info_chi = rp.build(lab, res=4, slice_mm=90, b0=7.0, fat_ppm=0.0, chi_on=True, cavity=True)
rp.preview(out_dir / "phantom_chi.png", data_chi, lab_chi)
print("CHI (4 mm, slc 90, cavity):", info_chi, "NaN:", np.isnan(data_chi).any())
print("Gate 2(b) NUMERIC CHECKS: PASS (now inspect PNGs visually)")
