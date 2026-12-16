# Chemical Shift and Susceptibility Effects in 7 T Spiral-Out MRI (JEMRIS + BrainWeb + BART)

> **Live Interactive Physics Report:** https://youssefwanis.github.io/jemris-brainweb-phantom/
> **Live 20-Min Interactive React Presentation (Dual-Screen Presenter View, press `P` / `→`):** https://youssefwanis.github.io/jemris-brainweb-phantom/presentation.html
>
> **Status:** All Gates 0–8 + 2 mm convergence study complete and verified.
> Reports & logs: [`report/FINAL_REPORT.md`](report/FINAL_REPORT.md) | [`report/UPDATED_PROPOSAL.md`](report/UPDATED_PROPOSAL.md) | [`report/PRESENTATION_20MIN.md`](report/PRESENTATION_20MIN.md) | [`LOG.md`](LOG.md) | [`FIXLOG.md`](FIXLOG.md) | [`commands.sh`](commands.sh)

A reproducible Bloch-simulation and reconstruction framework for studying how **fat chemical shift** and **3D macroscopic susceptibility inhomogeneity** degrade 7 T spiral-out gradient-echo (GRE) MRI. Phantoms are built from the 1.0 mm isotropic BrainWeb discrete anatomical model, simulated with [JEMRIS](https://www.jemris.org/) (CVODE Bloch solver), and reconstructed with `python-ismrmrd-reco` / BART (`bart_jemris` inverse-NUFFT). All images are simulated, not scanner data.

---

## Quickstart (Run in 5 Steps)

### 1. Prerequisites
- **Python 3.10+** with the packages in [`requirements.txt`](requirements.txt) (`numpy`, `scipy`, `h5py`, `matplotlib`, `nibabel`, `scikit-image`, `pandas`).
- **JEMRIS** (`jemris` binary in `$PATH`; verified with `jemris 2.9.2`) and its uniform coil file (`uniform.xml`).
- **Reconstruction pipeline**: [`mrphysics-bonn/python-ismrmrd-reco`](https://github.com/mrphysics-bonn/python-ismrmrd-reco) (provides `spiralout_gre.xml` and `./send_data jemris`) plus the `mavel101/reco_server` Docker container listening on `localhost:9002`.
- **BrainWeb discrete anatomical volume** (`phantom_1.0mm_normal_crisp.mnc.gz`): download the *Discrete Model (Normal Brain, 1.0 mm, MINC)* from [BrainWeb](https://brainweb.bic.mni.mcgill.ca/anatomic_normal.html) and place it in `data/`.

> **Path check:** At the top of [`real_phantom.py`](real_phantom.py#L21-L24), verify that `REPO`, `SEQ`, and `COIL` match your local paths for `python-ismrmrd-reco` and `jemris`.

### 2. Install Python Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install nibabel scikit-image pandas
```

### 3. Verify the Reconstruction Server (Port 9002)
Before running long simulations, confirm that the MRD/BART server on `localhost:9002` responds:
```bash
cd ~/python-ismrmrd-reco
./send_data jemris example_data/simu/signals_spiralout_clean_slc30.h5 /tmp/reco_smoke_test.h5
# Expected: "Sent 16 acquisitions | Received 4 images ... Session complete"
```

### 4. Build, Simulate (Serial), and Reconstruct a Case
Always pass `--deterministic` (see [Solver Notes](#important-jemris-solver-notes-verified) below) and run `jemris` **serially, one case at a time** (do not use `mpirun`/`pjemris` under WSL memory limits):

```bash
# Example: 4 mm f0-centred susceptibility + 3.5 ppm fat chemical shift with anterior cavity
python real_phantom.py \
  --labels data/phantom_1.0mm_normal_crisp.mnc.gz \
  --name cs_chi_f0 \
  --res 4 --slice 90 --b0 7.0 \
  --chi --shim f0 --fat-ppm 3.5 --cavity --deterministic \
  --out study_out

# Run JEMRIS serially (~12 min at 4 mm / 1,745 spins; ~50 min at 2 mm / 6,943 spins)
(cd study_out/cs_chi_f0 && nohup jemris simu.xml > jemris.log 2>&1)

# Reconstruct via the BART ISMRMRD server
cd ~/python-ismrmrd-reco
./send_data jemris "$PWD/../study_out/cs_chi_f0/signals_ismrmrd.h5" "$PWD/../study_out/cs_chi_f0/recon.h5"
```

You can also pass `--run` and `--recon` directly to `real_phantom.py` to execute everything in one command (when `localhost:9002` is up). Each case writes `sample.h5`, `simu.xml`, `seq.xml`, `uniform.xml`, `phantom.png`, `params.json`, and after simulation/reconstruction `signals.h5`, `signals_ismrmrd.h5`, `recon.h5`.

> **Image orientation (`ORIENT = "T"`):** `bart_jemris` transposes images before writing ISMRMRD (`bart_jemris.py:268`). Apply `.T` to `image_1/data` (magnitude) and `image_2/data` (phase) to align reconstructed `220x220` images to the phantom `(x = L->R, y = P->A)` grid.

### 5. Reproduce Full Study Suites & Regenerate the Report
- **Core 4-case comparison (`ref`, `cs`, `chi_f0`, `cs_chi_f0`)**:
  ```bash
  for spec in "ref:" "cs:--fat-ppm 3.5" "chi_f0:--chi --shim f0" "cs_chi_f0:--chi --shim f0 --fat-ppm 3.5"; do
    name="${spec%%:*}"; flags="${spec#*:}"
    python real_phantom.py --labels data/phantom_1.0mm_normal_crisp.mnc.gz \
      --name "$name" --res 4 --slice 90 --b0 7.0 --cavity --deterministic $flags --out study_out
    (cd "study_out/$name" && nohup jemris simu.xml > jemris.log 2>&1)
  done
  ```
- **Single-spin spiral PSF (`0–1043 Hz`, ~1 min total)**: `python scripts/gate7_psf_sim.py` &rarr; reconstruct all 16 files &rarr; `python scripts/gate7_psf_analyze.py`
- **All exact replay commands**: see [`commands.sh`](commands.sh).
- **Regenerate the self-contained HTML physics report**: `python scripts/build_html_report.py` (writes `report/physics_report.html`).

---

## CLI Reference (`real_phantom.py`)

| Flag | Default | Description |
|---|---|---|
| `--labels PATH` | *(required)* | 3D 1 mm isotropic label volume (`.mnc.gz`, `.nii.gz`, or pre-oriented `.npy`). |
| `--name NAME` | *(required)* | Case subdirectory name (e.g., `ref`, `cs`, `chi_f0`, `cs_chi_f0`). |
| `--res INT` | `4` | Phantom grid spacing in mm; must divide `220` (`1, 2, 4, 5, 10`). `4 mm` &rarr; `55x55` (~1,745 spins, ~12 min); `2 mm` &rarr; `110x110` (~6,943 spins, ~50 min). |
| `--slice INT` | `90` | Axial slice index in the 1 mm standardized volume (`z = I->S`). |
| `--b0 FLOAT` | `7.0` | Static field strength in Tesla. |
| `--fat-ppm FLOAT` | `0.0` | Fat chemical-shift magnitude in ppm, applied negatively (`-fat_ppm * 42.577 * B0`; `3.5 ppm` &rarr; `-1043.14 Hz` at 7 T). |
| `--chi` | off | Compute 3D Fourier dipole susceptibility field (`(1/3 - kz^2/k^2)` kernel, `B0` along `z`). |
| `--cavity` | off | Carve an ellipsoidal frontal-sinus air cavity (`radii = 9, 7, 12 mm`, 14 mm behind anterior scalp). Use on `ref` too so geometry matches `chi`. |
| `--shim {none,f0,linear}` | `none` | Remove bulk brain-mask (`CSF/GM/WM/glial`) median (`f0`) or best-fit 2D linear plane (`linear`) from the susceptibility field before adding fat shift. |
| `--fat-preserve` | off | At coarse resolutions (e.g., 4 mm), label a coarse voxel as fat if its `res x res` 1 mm block has &ge;25% fat fraction (`39` vs `18` voxels at 4 mm slice 90). |
| `--deterministic` | off | **Recommended.** Sets `R2 = R2* = 1/T2*`, `PositionRandomness="0"`, and a `0.1 Hz` CVODE floor (`|df| < 0.1 -> +0.1 Hz`). |
| `--run` / `--recon` | off | Run `jemris simu.xml` and/or send `signals_ismrmrd.h5` to `localhost:9002`. |

---

## Sequence Parameters (Verified from `spiralout_gre.xml`)

| Parameter | Value |
|---|---|
| Trajectory | 2D spiral-out GRE, 15 interleaves, 64 dummy TRs |
| Readout duration $T_{\text{read}}$ | `9.878 ms` (4,940 ADC samples/interleaf, dwell time `2 us`) |
| Off-resonance scaling $Q = \|\Delta f\| T_{\text{read}}$ | `Q = 1.0` at `101.2 Hz`, `Q = 1.3` at `131.6 Hz`, `Q = 10.3` at `1043.1 Hz` |
| Matrix / FOV | `220 x 220`, `FOV = 220 x 220 mm` (`1.0 mm` nominal resolution), `FOVz = 1 mm` |
| Timing / Flip angle | `TE = 5.0 ms`, `TR = 1000 ms`, `FA = 10 deg`, 2 kHz apodized sinc RF (`Zeros = 2.5`) |
| Gradients | `GradMaxAmpl = 13 mT/m`, `GradSlewRate = 32 T/m/s`, raster `10 us` |
| Reconstruction | BART `nufft -i -m 15 -l 0.05 -t -d 220:220:1` (`bart_jemris`, uniform single coil) |

---

## Important JEMRIS Solver Notes (Verified)

Two numerical issues in JEMRIS 2.9.2 were diagnosed directly in source code and fixed by `--deterministic` (full evidence in [`FIXLOG.md`](FIXLOG.md)):
1. **Per-spin stochastic Cauchy $R_2'$ noise (`Sample.cpp:332-346`, `Sample.h:424`):** With `R2* > R2` and 1 spin/voxel, JEMRIS draws a `clock()`-seeded Cauchy frequency kick per spin plus 1% position jitter, creating **87.9%** run-to-run k-space variance on identical inputs. Setting `R2 = R2* = 1/T2*` and `PositionRandomness="0"` yields **0.000000%** variance.
2. **Exact $\Delta f = 0.0\text{ Hz}$ cylindrical singularity (`Bloch_CV_Model.cpp:158-159`):** Over `TR = 1000 ms`, short-$T_2^*$ spins decay to $M_{xy} \ll \text{ATOL1}$ and hit a clamped `1/Mxy` singularity at exact `df = 0.0 Hz`, losing **29–45%** of flip-angle signal across interleaves. Applying a `0.1 Hz` floor (`Q = 0.00099` cycles = `0.36 deg`) recovers the analytical Ernst equation to **0.00–0.01%**.

---

## Summary of Verified 4 mm Findings (See [Live Report](https://youssefwanis.github.io/jemris-brainweb-phantom/))

- **Gate 7 PSF (`0–1043 Hz`, centre & +60 mm):** FWHM grows strictly monotonically (`1.47 -> 1.61 -> 5.82 -> 7.69 -> 11.49 -> 16.70 -> 33.79 -> 59.14 mm`, $\approx 5.75\,Q\text{ mm}$ for $Q \ge 1$). Single-peak to ring-like transition occurs **between 50 Hz ($Q = 0.49$) and 100 Hz ($Q = 0.99$)** (earlier than $Q = 1.3$). Centre vs +60 mm shift-invariance holds to **1.2–1.6% L2** through 600 Hz.
- **Gate 6a Susceptibility & Shimming:** Uncentred `chi` (`68.4%` global L2 vs `ref_reg`, `55.6%` central brain core) is confounded by a `-50.6 Hz` bulk head demagnetization shift. `f0`-centring (`chi_f0`) cuts central brain-core (`<10 Hz`) error **4–8x** (`55.6% -> 14.1%` at 220x220; `45.8% -> 5.6%` at 55x55), while unshimmable 2nd-order quadratic dome fields and the anterior sinus dipole (`peri_cav = 85.1%`) keep global error at `52.4%` (`49.3%` with linear shimming).
- **Gate 6b Fat Density Scaling:** Doubling scalp fat voxels from `18` (nn, 1.03%) to `39` (`--fat-preserve`, 2.23%) scales global rel L2 cleanly by $\sqrt{39/18} \approx 1.47\times$ (`9.32% -> 13.86%`; near-fat `32.9% -> 37.7%`; fat ROI `82.6% -> 84.5%`).

---

## Limitations & Assumptions
- **Deterministic GRE $T_2^*$ model** (`R2 = R2* = 1/T2*`) replaces JEMRIS's random Lorentzian $T_2'$ dephasing; **no intravoxel dephasing** (1 spin/voxel).
- **2D single slice (`z = 0`)**, uniform single coil, zero thermal noise (susceptibility is computed in 3D before extracting slice 90).
- Only GM/WM $M_0, T_1, T_2^*$ follow published 7 T values (Qian et al. 2010); other tissues and susceptibilities are assumed values in [`real_phantom.py`](real_phantom.py#L34-L45).
- At 4 mm spacing inside a 1 mm recon grid, discrete spins form a 4-pixel lattice; a 2 mm convergence study (6,943 spins, 78 fat voxels) is currently underway.

---

## Local Web UI
[`engine_ui.py`](engine_ui.py) provides an optional local browser UI (`python engine_ui.py`, then open `http://localhost:8000`) for launching cases and viewing previews; see [`docs/USING_THE_UI.md`](docs/USING_THE_UI.md).
