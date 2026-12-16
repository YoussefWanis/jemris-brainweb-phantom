#!/usr/bin/env python3
"""Gate 7: Single-spin spiral-out PSF simulations (deterministic mode, centre and +60 mm off-centre)."""
import json, pathlib, shutil, subprocess, time
import h5py
import numpy as np

HOME = pathlib.Path.home()
REPO = HOME / "python-ismrmrd-reco"
SEQ = REPO / "example_sequences/jemris/simu/spiralout_gre.xml"
COIL = HOME / "jemris/share/angio_simu/simu/uniform.xml"
OUT = HOME / "study_work/study_v2/gate7_psf"

OFFSETS_HZ = [0, 50, 100, 132, 200, 300, 600, 1043]
POSITIONS = {
    "center": (27, 27),    # (x=0 mm, y=0 mm) on 55x55 grid at 4 mm
    "off60":  (42, 27),    # (x=+60 mm, y=0 mm) on 55x55 grid at 4 mm
}
# Deterministic 7 T GM-like single spin: M0=1.0, T1=2132 ms, R2=R2*=1/24.2 ms^-1
M0 = 1.0
T1_MS = 2132.0
T2S_MS = 24.2
RES_MM = 4.0
N_GRID = 55

SIMU_XML = """<?xml version="1.0" encoding="utf-8"?>
<simulate name="JEMRIS">
   <sample name="phantom" uri="sample.h5"/>
   <RXcoilarray uri="uniform.xml"/>
   <TXcoilarray uri="uniform.xml"/>
   <parameter ConcomitantFields="0" EvolutionPrefix="evol" EvolutionSteps="0" RandomNoise="0" PositionRandomness="0"/>
   <sequence name="spiral" uri="seq.xml"/>
   <model name="Bloch" type="CVODE"/>
</simulate>
"""

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {
        "offsets_hz": OFFSETS_HZ,
        "positions": POSITIONS,
        "res_mm": RES_MM,
        "n_grid": N_GRID,
        "M0": M0,
        "T1_ms": T1_MS,
        "T2_ms": T2S_MS,
        "T2s_ms": T2S_MS,
        "PositionRandomness": 0,
        "T_read_ms": 9.878,
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2))

    t0 = time.time()
    for pos_name, (ix, iy) in POSITIONS.items():
        for df in OFFSETS_HZ:
            cdir = OUT / f"{pos_name}_df{df}"
            cdir.mkdir(parents=True, exist_ok=True)
            data = np.zeros((N_GRID, N_GRID, 5), dtype=np.float64)
            data[ix, iy, 0] = M0
            data[ix, iy, 1] = 1.0 / T1_MS
            data[ix, iy, 2] = 1.0 / T2S_MS
            data[ix, iy, 3] = 1.0 / T2S_MS
            data[ix, iy, 4] = 2.0 * np.pi * float(df)

            with h5py.File(cdir / "sample.h5", "w") as f:
                g = f.create_group("sample")
                g.create_dataset("data", data=data)
                g.create_dataset("resolution", data=np.array([[RES_MM], [RES_MM], [1.0]]))
                g.create_dataset("offset", data=np.zeros((3, 1)))

            shutil.copy(SEQ, cdir / "seq.xml")
            shutil.copy(COIL, cdir / "uniform.xml")
            (cdir / "simu.xml").write_text(SIMU_XML)

            ts = time.time()
            proc = subprocess.run(["jemris", "simu.xml"], cwd=cdir, capture_output=True, text=True, check=True)
            (cdir / "jemris.log").write_text(proc.stdout + "\n" + proc.stderr)
            print(f"{pos_name:6s} df={df:4d} Hz: done in {time.time() - ts:.2f} s")

    print(f"All 16 PSF simulations completed in {time.time() - t0:.2f} s.")

if __name__ == "__main__":
    main()
