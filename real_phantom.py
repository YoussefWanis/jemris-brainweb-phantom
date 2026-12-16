#!/usr/bin/env python3
"""
real_phantom.py - build a JEMRIS phantom from a realistic tissue-label volume
(e.g. the BrainWeb discrete anatomical model), then optionally simulate + reconstruct.

What it does
  1. loads a 3D integer label volume (1 mm isotropic assumed)
  2. optionally carves an air cavity ("sinus") into it
  3. maps labels -> M0, R1, R2, R2*  (7 T values, see TISSUE table)
  4. computes the susceptibility-induced field from the 3D geometry (FFT dipole model)
  5. adds the fat chemical shift (negative frequency offset) to the fat label
  6. extracts one axial slice, writes JEMRIS sample.h5 (Nx, Ny, 5), preview PNG
  7. --run: jemris simu.xml ;  --recon: send to the recon server

Everything marked CHECK is an assumption; see the notes printed at the end.
Run the single-spin unit/sign test first (off-resonance column assumed rad/s).
"""
import argparse, json, pathlib, shutil, subprocess
import numpy as np

HOME = pathlib.Path.home()
REPO = HOME / "python-ismrmrd-reco"
SEQ = REPO / "example_sequences/jemris/simu/spiralout_gre.xml"
COIL = HOME / "jemris/share/angio_simu/simu/uniform.xml"
GAMMA = 42.577                 # MHz/T
HZ2RADS = 2 * np.pi            # CHECK: off-resonance column assumed to be rad/s
FOV_MM = 220.0                 # must match the sequence FOV
IN_GROUP = "dataset"           # same input group as your working client command

# BrainWeb discrete model labels (normal brain): 0 background, 1 CSF, 2 GM, 3 WM, 4 fat,
# 5 muscle/skin, 6 skin, 7 skull, 8 glial, 9 connective.
# columns: name, M0, T1 [ms], T2 [ms], T2* [ms], susceptibility [ppm, SI]
# GM/WM M0, T1, T2* at 7 T follow Qian et al. 2010; everything else is ASSUMED.
TISSUE = {
    0: ("background/air", 0.00, 1000, 100, 100, 0.4),
    1: ("CSF",            1.00, 4000, 1000, 200, -9.0),
    2: ("GM",             0.88, 2132, 50, 24.2, -9.0),
    3: ("WM",             0.74, 1220, 45, 23.3, -9.0),
    4: ("fat",            0.90, 400, 40, 20, -9.0),
    5: ("muscle/skin",    0.70, 1500, 30, 20, -9.0),
    6: ("skin",           0.70, 1500, 30, 20, -9.0),
    7: ("skull",          0.10, 500, 5, 3, -10.0),
    8: ("glial",          0.88, 2132, 50, 24.2, -9.0),
    9: ("connective",     0.70, 1500, 30, 20, -9.0),
}
FAT_LABEL = 4

SIMU_XML = """<?xml version="1.0" encoding="utf-8"?>
<simulate name="JEMRIS">
   <sample name="phantom" uri="sample.h5"/>
   <RXcoilarray uri="uniform.xml"/>
   <TXcoilarray uri="uniform.xml"/>
   <parameter ConcomitantFields="0" EvolutionPrefix="evol" EvolutionSteps="0" RandomNoise="0"{extra_params}/>
   <sequence name="spiral" uri="seq.xml"/>
   <model name="Bloch" type="CVODE"/>
</simulate>
"""


# ------------------------------------------------------------------ loading
def load_labels(path):
    path = pathlib.Path(path)
    if path.suffix == ".npy":
        lab = np.load(path)
    else:
        import nibabel as nib                       # reads .nii(.gz) and .mnc
        from nibabel.orientations import io_orientation, apply_orientation
        img = nib.load(str(path))
        lab = np.squeeze(np.asarray(img.dataobj))
        # reorient to x = left->right, y = posterior->anterior, z = inferior->superior
        lab = apply_orientation(lab, io_orientation(img.affine))
    lab = np.rint(np.squeeze(lab)).astype(int)
    if lab.ndim != 3:
        raise SystemExit(f"Expected a 3D label volume, got shape {lab.shape}")
    return np.clip(lab, 0, 9)


def add_cavity(lab, res_mm, slice_z, depth_mm, radii_mm):
    """Replace an ellipsoid just behind the front of the head with air.
    depth_mm: distance of the cavity centre behind the most anterior head voxel of this slice.
    Axes: x = left-right, y = posterior->anterior, z = inferior->superior (B0 along z)."""
    head = lab[:, :, slice_z] > 0
    ys = np.where(head.any(axis=0))[0]
    y_front = ys.max()
    xs = np.where(head[:, y_front - 2])[0] if head[:, y_front - 2].any() else np.where(head.any(axis=1))[0]
    cx, cy, cz = int(np.mean(xs)), int(y_front - depth_mm / res_mm), slice_z
    rx, ry, rz = [r / res_mm for r in radii_mm]
    X, Y, Z = np.ogrid[:lab.shape[0], :lab.shape[1], :lab.shape[2]]
    mask = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 + ((Z - cz) / rz) ** 2 <= 1.0
    out = lab.copy()
    out[mask] = 0
    return out, (cx, cy, cz)


# ------------------------------------------------------------------ physics
def susceptibility_field_hz(lab, res_mm, b0):
    """Field offset (Hz) from the 3D susceptibility distribution, B0 along the 3rd axis:
    dB/B0 = IFFT[(1/3 - kz^2/k^2) * FFT(chi)]  (standard dipole model, chi in ppm)."""
    lut = np.array([TISSUE[k][5] for k in range(10)])
    chi = lut[lab]
    S = int(2 ** np.ceil(np.log2(1.3 * max(chi.shape))))     # zero-padded cube, limits wrap-around
    pad = np.full((S, S, S), TISSUE[0][5])                   # surrounded by air
    o = [(S - n) // 2 for n in chi.shape]
    pad[o[0]:o[0] + chi.shape[0], o[1]:o[1] + chi.shape[1], o[2]:o[2] + chi.shape[2]] = chi
    k = np.fft.fftfreq(S, d=res_mm)
    kx, ky, kz = np.meshgrid(k, k, k, indexing="ij")
    k2 = kx ** 2 + ky ** 2 + kz ** 2
    k2[0, 0, 0] = 1.0
    d = 1.0 / 3.0 - kz ** 2 / k2
    d[0, 0, 0] = 0.0
    ppm = np.real(np.fft.ifftn(np.fft.fftn(pad) * d))
    ppm = ppm[o[0]:o[0] + chi.shape[0], o[1]:o[1] + chi.shape[1], o[2]:o[2] + chi.shape[2]]
    return ppm * GAMMA * b0                                  # ppm * MHz/T * T = Hz


def fit2d(a, n):
    """Centre pad/crop the first two axes to n x n."""
    out = np.zeros((n, n) + a.shape[2:], dtype=a.dtype)
    sx, sy = a.shape[:2]
    ix0, ox0 = max((sx - n) // 2, 0), max((n - sx) // 2, 0)
    iy0, oy0 = max((sy - n) // 2, 0), max((n - sy) // 2, 0)
    wx, wy = min(sx, n), min(sy, n)
    out[ox0:ox0 + wx, oy0:oy0 + wy] = a[ix0:ix0 + wx, iy0:iy0 + wy]
    return out


BRAIN_LABELS = (1, 2, 3, 8)    # CSF, GM, WM, glial (brain parenchyma + CSF mask for f0 / linear shimming)


def build(lab1mm, res, slice_mm, b0, fat_ppm, chi_on, cavity,
          deterministic=False, fat_preserve=False, fat_frac_thresh=0.25,
          shim="none", df_floor_hz=0.1):
    if FOV_MM % res:
        raise SystemExit(f"--res must divide {FOV_MM:g} mm (try 1, 2, 4, 5, 10)")
    lab = lab1mm[::res, ::res, ::res].copy()                  # nearest-neighbour downsampling
    zi = slice_mm // res
    if fat_preserve and res > 1:
        nx_b = lab1mm.shape[0] // res
        ny_b = lab1mm.shape[1] // res
        sl1 = lab1mm[:nx_b * res, :ny_b * res, slice_mm]
        fat_frac = (sl1.reshape(nx_b, res, ny_b, res) == FAT_LABEL).mean(axis=(1, 3))
        # Replace stale z=zi*res fat labels with exact z=slice_mm nearest-neighbour non-fat labels,
        # then set strictly the voxels with >=25% 1mm fat fraction to FAT_LABEL (39 voxels at res=4, slc=90).
        sl_nn_exact = lab1mm[:nx_b * res:res, :ny_b * res:res, slice_mm]
        cur = lab[:nx_b, :ny_b, zi]
        stale_fat = (cur == FAT_LABEL) & (fat_frac < fat_frac_thresh)
        # Fallback for any stale fat voxel whose exact slice_mm nn is still fat -> skin (6)
        repl = np.where(sl_nn_exact == FAT_LABEL, 6, sl_nn_exact)
        cur[stale_fat] = repl[stale_fat]
        cur[fat_frac >= fat_frac_thresh] = FAT_LABEL
        lab[:nx_b, :ny_b, zi] = cur
    info = {"deterministic": deterministic, "fat_preserve": fat_preserve, "shim": shim}
    if cavity:
        lab, c = add_cavity(lab, res, zi, depth_mm=14, radii_mm=(9, 7, 12))
        info["cavity_centre_vox"] = c
    lut = {j: np.array([TISSUE[k][j] for k in range(10)]) for j in range(1, 6)}
    sl = lab[:, :, zi]
    M0, T1, T2, T2s = (lut[j][sl] for j in (1, 2, 3, 4))
    dw = np.zeros(sl.shape)
    if chi_on:
        dw_chi = susceptibility_field_hz(lab, res, b0)[:, :, zi]
        brain_mask = np.isin(sl, BRAIN_LABELS)
        if shim == "f0":
            f0_med = float(np.median(dw_chi[brain_mask]))
            dw_chi = dw_chi - f0_med
            info["shim_f0_hz"] = f0_med
        elif shim == "linear":
            X, Y = np.meshgrid(np.arange(sl.shape[0]), np.arange(sl.shape[1]), indexing="ij")
            A = np.column_stack([np.ones(brain_mask.sum()), X[brain_mask], Y[brain_mask]])
            coef, _, _, _ = np.linalg.lstsq(A, dw_chi[brain_mask], rcond=None)
            plane = coef[0] + coef[1] * X + coef[2] * Y
            dw_chi = dw_chi - plane
            info["shim_linear_coef"] = [float(x) for x in coef]
        elif shim != "none":
            raise SystemExit(f"Unknown --shim mode: {shim}")
        dw += dw_chi
    dw[sl == FAT_LABEL] += -fat_ppm * GAMMA * b0              # fat is BELOW water in frequency
    if deterministic and df_floor_hz > 0:
        # Avoid JEMRIS Bloch_CV_Model exact-df=0 cylindrical singularity (|df|<0.1 Hz -> +0.1 Hz)
        near_zero = (M0 > 0) & (np.abs(dw) < df_floor_hz)
        dw[near_zero] = df_floor_hz
        info["df_floor_hz"] = float(df_floor_hz)
        info["df_floor_applied_count"] = int(near_zero.sum())
    dw[M0 == 0] = 0.0
    n = int(FOV_MM // res)
    r2_eff = (1 / T2s) if deterministic else (1 / T2)
    data = np.stack([M0, 1 / T1, r2_eff, 1 / T2s, dw * HZ2RADS], axis=-1)
    data = fit2d(data, n)
    lab_img = fit2d(sl, n)
    info.update(n=n, spins=int((data[..., 0] > 0).sum()),
                fat_voxels=int((lab_img == FAT_LABEL).sum()),
                dB_hz_range=(float(dw[M0 > 0].min()), float(dw[M0 > 0].max())))
    return data, lab_img, info


def write_sample(path, data, res):
    import h5py
    with h5py.File(path, "w") as f:
        g = f.create_group("sample")
        g.create_dataset("data", data=data)
        g.create_dataset("resolution", data=np.array([[res], [res], [1.0]]))
        g.create_dataset("offset", data=np.zeros((3, 1)))


def preview(path, data, lab_img):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(12, 4))
    ax[0].imshow(lab_img.T, origin="lower", cmap="tab10"); ax[0].set_title("labels")
    ax[1].imshow(data[..., 0].T, origin="lower", cmap="gray"); ax[1].set_title("M0")
    im = ax[2].imshow(data[..., 4].T / HZ2RADS, origin="lower", cmap="RdBu_r")
    ax[2].set_title("off-resonance (Hz)"); plt.colorbar(im, ax=ax[2], fraction=0.046)
    for a in ax: a.axis("off")
    plt.tight_layout(); plt.savefig(path, dpi=130); plt.close()


# ------------------------------------------------------------------ running
def write_simu_files(case, deterministic=False):
    shutil.copy(SEQ, case / "seq.xml")
    shutil.copy(COIL, case / "uniform.xml")
    extra = ' PositionRandomness="0"' if deterministic else ""
    (case / "simu.xml").write_text(SIMU_XML.format(extra_params=extra))


def run_jemris(case, deterministic=False):
    write_simu_files(case, deterministic=deterministic)
    subprocess.run(["jemris", "simu.xml"], cwd=case, check=True)


def recon(case):
    out = case / "recon.h5"
    out.unlink(missing_ok=True)
    subprocess.run(["uv", "run", "python", "python-ismrmrd-server/client.py", "-c", "bart_jemris",
                    "-g", IN_GROUP, "-o", str(out), str(case / "signals_ismrmrd.h5")],
                   cwd=REPO, check=True)
    import h5py
    with h5py.File(out) as f:                                 # image_1 = magnitude, image_2 = phase
        grp = f[list(f.keys())[0]]                              # group is named by a timestamp
        mag = np.squeeze(grp["image_1/data"][()]).astype(float)
        ph = np.squeeze(grp["image_2/data"][()]).astype(float)
    np.save(case / "img.npy", mag); np.save(case / "phase.npy", ph)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.imsave(case / "recon.png", mag / mag.max(), cmap="gray")
    print("reconstructed:", case / "recon.png")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--labels", required=True, help="label volume (.nii/.nii.gz/.mnc/.npy), 1 mm isotropic")
    p.add_argument("--name", required=True, help="case name, e.g. ref, cs, chi, cs_chi")
    p.add_argument("--res", type=int, default=4, help="phantom resolution in mm (divides 220)")
    p.add_argument("--slice", type=int, default=90, help="axial slice index in the 1 mm volume")
    p.add_argument("--b0", type=float, default=7.0)
    p.add_argument("--fat-ppm", type=float, default=0.0, help="fat shift magnitude (applied as negative)")
    p.add_argument("--chi", action="store_true", help="include susceptibility-induced field")
    p.add_argument("--cavity", action="store_true", help="carve an air cavity (geometry only unless --chi)")
    p.add_argument("--out", default=str(HOME / "study_work/study_real"))
    p.add_argument("--deterministic", action="store_true",
                   help="deterministic GRE T2* (R2=R2S=1/T2*, PositionRandomness=0, 0.1 Hz CVODE floor)")
    p.add_argument("--fat-preserve", action="store_true",
                   help="preserve fat label in coarse voxels with >=25%% 1mm fat fraction")
    p.add_argument("--shim", choices=["none", "f0", "linear"], default="none",
                   help="remove brain-mask median (f0) or best-fit linear plane (linear) from chi field")
    p.add_argument("--run", action="store_true", help="run jemris")
    p.add_argument("--recon", action="store_true", help="reconstruct signals_ismrmrd.h5")
    a = p.parse_args()

    lab = load_labels(a.labels)
    data, lab_img, info = build(lab, a.res, a.slice, a.b0, a.fat_ppm, a.chi, a.cavity,
                                deterministic=a.deterministic, fat_preserve=a.fat_preserve, shim=a.shim)
    case = pathlib.Path(a.out) / a.name
    case.mkdir(parents=True, exist_ok=True)
    write_sample(case / "sample.h5", data, a.res)
    write_simu_files(case, deterministic=a.deterministic)
    preview(case / "phantom.png", data, lab_img)
    (case / "params.json").write_text(json.dumps({**vars(a), **info}, indent=1, default=str))
    print(f"{a.name}: {info['n']}x{info['n']} grid, {info['spins']} spins, {info['fat_voxels']} fat, "
          f"off-resonance {info['dB_hz_range'][0]:.0f}..{info['dB_hz_range'][1]:.0f} Hz")
    print("preview:", case / "phantom.png")
    if a.run:
        run_jemris(case, deterministic=a.deterministic)
    if a.recon:
        recon(case)


if __name__ == "__main__":
    main()
