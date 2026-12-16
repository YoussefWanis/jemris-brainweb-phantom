#!/usr/bin/env python3
"""Gate 3: Single-spin unit and sign test for JEMRIS off-resonance column (resolves U1, U2).

Runs JEMRIS twice on a 55x55 grid (4 mm resolution, same sequence & uniform coil as the real study)
with ONE spin having M0=1.0 at voxel (27, 27) (all other voxels M0=0):
  - run_0: off-resonance column = 0.0
  - run_v: off-resonance column = v = 2*pi*50 (= 314.159265...)

Inspects signals.h5 (and compares with a shipped signals file), computes unwrapped phase of
S_v / S_0 over the readout, fits linear slope d(phase)/dt in rad/s, and checks slope/v.
"""
import argparse, pathlib, shutil, subprocess, sys
import numpy as np
import h5py

HOME = pathlib.Path.home()
REPO = HOME / "python-ismrmrd-reco"
SEQ = REPO / "example_sequences/jemris/simu/spiralout_gre.xml"
COIL = HOME / "jemris/share/angio_simu/simu/uniform.xml"

SIMU_XML = """<?xml version="1.0" encoding="utf-8"?>
<simulate name="JEMRIS">
   <sample name="phantom" uri="sample.h5" PositionRandomness="0"/>
   <RXcoilarray uri="uniform.xml"/>
   <TXcoilarray uri="uniform.xml"/>
   <parameter ConcomitantFields="0" EvolutionPrefix="evol" EvolutionSteps="0" RandomNoise="0"/>
   <sequence name="spiral" uri="seq.xml"/>
   <model name="Bloch" type="CVODE"/>
</simulate>
"""


def dump_h5_structure(path, label):
    print(f"\n--- HDF5 structure: {label} ({path}) ---")
    with h5py.File(path, "r") as f:
        def visitor(name, obj):
            if isinstance(obj, h5py.Dataset):
                print(f"  DS  /{name}: shape={obj.shape}, dtype={obj.dtype}")
            else:
                print(f"  GRP /{name}")
        f.visititems(visitor)


def run_single_spin(run_dir, offres_val, res=4, n=55, pos=(27, 27)):
    run_dir = pathlib.Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    data = np.zeros((n, n, 5), dtype=np.float64)
    ix, iy = pos
    # M0=1.0, R1=1/1000 ms^-1, R2=1/100 ms^-1, R2*=1/100 ms^-1 (equal to R2 so R2'=0 -> no random Lorentzian draw!), off-res=offres_val
    data[ix, iy, 0] = 1.0
    data[ix, iy, 1] = 1.0 / 1000.0
    data[ix, iy, 2] = 1.0 / 100.0
    data[ix, iy, 3] = 1.0 / 100.0
    data[ix, iy, 4] = offres_val

    with h5py.File(run_dir / "sample.h5", "w") as f:
        g = f.create_group("sample")
        g.create_dataset("data", data=data)
        g.create_dataset("resolution", data=np.array([[float(res)], [float(res)], [1.0]]))
        g.create_dataset("offset", data=np.zeros((3, 1)))

    shutil.copy(SEQ, run_dir / "seq.xml")
    shutil.copy(COIL, run_dir / "uniform.xml")
    (run_dir / "simu.xml").write_text(SIMU_XML)
    res_proc = subprocess.run(["jemris", "simu.xml"], cwd=run_dir, capture_output=True, text=True, check=True)
    (run_dir / "jemris.log").write_text(res_proc.stdout + "\n" + res_proc.stderr)
    return res_proc.stdout + res_proc.stderr


def load_signal(sig_path):
    with h5py.File(sig_path, "r") as f:
        t = f["signal/times"][()]        # in ms (verify below)
        chan = f["signal/channels/00"][()]  # (N, 3) -> Mx, My, Mz
    S = chan[:, 0] + 1j * chan[:, 1]
    return t, S, chan


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--v", type=float, default=2 * np.pi * 50.0,
                   help="Raw value placed in off-resonance column (default: 2*pi*50 = 314.159265)")
    p.add_argument("--out", default="/home/wanis/study_work/unit_test_run")
    args = p.parse_args()

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print(f"Running JEMRIS single-spin test with v = {args.v:.6f} (2*pi*50 = {2*np.pi*50:.6f})...")
    log0 = run_single_spin(out / "run_0", 0.0)
    logv = run_single_spin(out / "run_v", args.v)
    print("run_0 jemris output tail:", "\n".join(log0.strip().splitlines()[-8:]))
    print("run_v jemris output tail:", "\n".join(logv.strip().splitlines()[-8:]))

    # Inspect HDF5 structures
    dump_h5_structure(out / "run_0/signals.h5", "unit_test run_0 signals.h5")
    if (out / "run_0/signals_ismrmrd.h5").exists():
        dump_h5_structure(out / "run_0/signals_ismrmrd.h5", "unit_test run_0 signals_ismrmrd.h5")
    shipped = REPO / "example_data/simu/signals_spiralout_clean_slc30.h5"
    if shipped.exists():
        dump_h5_structure(shipped, "shipped signals_spiralout_clean_slc30.h5")

    t0, S0, c0 = load_signal(out / "run_0/signals.h5")
    tv, Sv, cv = load_signal(out / "run_v/signals.h5")
    assert np.allclose(t0, tv), "Time vectors differ!"
    print(f"\nTotal signal samples: {len(t0)}, t range: {t0[0]:.4f} .. {t0[-1]:.4f} (ms)")

    # Segment into readouts (large gaps in t correspond to TR = 1000 ms)
    dt = np.diff(t0)
    gaps = np.where(dt > 1.0)[0]
    starts = np.concatenate([[0], gaps + 1])
    ends = np.concatenate([gaps + 1, [len(t0)]])
    print(f"Detected {len(starts)} readout blocks:")
    for i in range(min(5, len(starts))):
        s, e = starts[i], ends[i]
        print(f"  Block {i}: idx [{s}:{e}] (len={e-s}), t={t0[s]:.4f}..{t0[e-1]:.4f} ms, T_read={t0[e-1]-t0[s]:.4f} ms, dt_med={np.median(np.diff(t0[s:e])):.6f} ms, |S0|_med={np.median(np.abs(S0[s:e])):.4e}")

    # Analyze the first full imaging readout block (block with ~4940 samples)
    img_blocks = [i for i in range(len(starts)) if (ends[i] - starts[i]) >= 4000]
    print(f"Imaging readout blocks (>=4000 samples): {len(img_blocks)}")

    slopes_rad_per_s = []
    for idx in img_blocks:
        s, e = starts[idx], ends[idx]
        tb_s = (t0[s:e] - t0[s]) * 1e-3  # convert ms -> seconds
        ratio = Sv[s:e] / S0[s:e]
        phase = np.unwrap(np.angle(ratio))
        slope, intercept = np.polyfit(tb_s, phase, 1)
        resid = np.max(np.abs(phase - (slope * tb_s + intercept)))
        slopes_rad_per_s.append(slope)
        if idx == img_blocks[0]:
            print(f"\nFirst imaging readout (block {idx}, len={e-s}, T_read={tb_s[-1]*1e3:.4f} ms):")
            print(f"  Unwrapped phase(S_v/S_0) span: {phase[0]:.6f} -> {phase[-1]:.6f} rad (delta = {phase[-1]-phase[0]:.6f} rad)")
            print(f"  Linear fit slope = {slope:.6f} rad/s ({slope/(2*np.pi):.6f} Hz)")
            print(f"  Max linear fit residual = {resid:.6e} rad")
            print(f"  slope / v = {slope / args.v:.6f}")

    mean_slope = float(np.mean(slopes_rad_per_s))
    std_slope = float(np.std(slopes_rad_per_s))
    print(f"\nAcross all {len(img_blocks)} imaging readouts:")
    print(f"  mean slope = {mean_slope:.6f} +/- {std_slope:.6e} rad/s ({mean_slope/(2*np.pi):.6f} Hz)")
    print(f"  mean(slope) / v = {mean_slope / args.v:.6f}")


if __name__ == "__main__":
    main()
