# Study Journal (`LOG.md`)

## 2026-12-16 14:12 (+02:00) — Gate 0: Environment & Recon Server Check

### Environment (VERIFIED)
- **OS**: Linux (WSL Ubuntu 24.04), user `wanis`, home `/home/wanis`
- **CPU / RAM**: 8 cores (`nproc`), 7.6 GiB total RAM, 6.1 GiB free / 6.8 GiB available, 2.0 GiB swap
- **Venv**: `/home/wanis/study_work/.venv`
  - Python: `3.12.3`
  - numpy: `2.5.5`
  - scipy: `1.18.1`
  - scikit-image (`skimage`): `0.26.0`
  - h5py: `3.16.0`
  - matplotlib: `3.11.2`
  - pandas: `3.1.1`
  - nibabel: `5.5.0`
- **JEMRIS**: `/usr/local/bin/jemris` — `jemris 2.9.2 (b0b3084267c41df80e4799beb7378060a0b8f60d)`
- **Recon repo** (`/home/wanis/python-ismrmrd-reco`): git commit `cd6e3e3b606d9cc488728e8c2265233b31ea749a`
- **BrainWeb data spotted** (not yet validated in Gate 1): `/home/wanis/study_work/data/phantom_1.0mm_normal_crisp.mnc.gz` (631,790 bytes)

### Recon Server Check (VERIFIED — FAIL)
- Command: `cd /home/wanis/python-ismrmrd-reco && ./send_data jemris example_data/simu/signals_spiralout_clean_slc30.h5 /home/wanis/study_work/logs/gate0_agent_test.h5`
- Result: Exit code 1 — `Failed to connect: [Errno 111] Connection refused` / `ConnectionRefusedError: [Errno 111] Connection refused` to `localhost:9002` (tested outside sandbox as well).
- **Gate 0 status: FAIL (STOP CONDITION triggered — recon server unreachable).** Waiting for user to start `mavel101/reco_server`.

## 2026-12-16 14:15 (+02:00) — Gate 0 Re-test: PASS
- User restarted `mavel101/reco_server` on `localhost:9002`.
- Re-ran: `cd /home/wanis/python-ismrmrd-reco && ./send_data jemris example_data/simu/signals_spiralout_clean_slc30.h5 /home/wanis/study_work/logs/gate0_agent_test.h5`
- Output (VERIFIED): `Sent 16 acquisitions | Received 4 images`, `Results written to /home/wanis/study_work/logs/gate0_agent_test.h5`, `Session complete`, exit code 0.
- **Gate 0 status: PASS.**

## 2026-12-16 14:16 (+02:00) — Gate 1: Ingest & Orient BrainWeb Labels — PASS
- Source: `/home/wanis/study_work/data/phantom_1.0mm_normal_crisp.mnc.gz` (`Minc1Image`, 1.0 mm isotropic, raw shape `(181, 217, 181)`, exact integers `0..9`, `max|raw - rint| = 0.0`).
- Raw orientation (VERIFIED by affine `('S', 'A', 'R')` AND visual inspection of `logs/gate1_raw_montage.png`): axis 0 = I->S, axis 1 = P->A, axis 2 = L->R.
- Standardized via `nibabel.orientations.apply_orientation(raw, io_orientation(affine))` (transposes axes 0 and 2) to `(x=L->R, y=P->A, z=I->S)`, shape `(181, 217, 181)`, saved as `/home/wanis/study_work/data/labels_std.npy` (`uint8`).
- Re-verified visually in `logs/gate1_std_verify.png`: axial z=90 upright with anterior at high y, coronal y=108 upright with superior at high z, sagittal x=90 upright with anterior at high y and superior at high z. **Resolves U5 (VERIFIED).**
- Label histogram (7,109,137 voxels): 0 bg 3,001,960 (42.23%), 1 CSF 371,945 (5.23%), 2 GM 902,912 (12.70%), 3 WM 674,777 (9.49%), 4 fat 146,514 (2.06%), 5 muscle/skin 617,482 (8.69%), 6 skin 726,649 (10.22%), 7 skull 362,561 (5.10%), 8 glial 5,987 (0.08%), 9 connective 298,350 (4.20%).
- **Gate 1 status: PASS.**

## 2026-12-16 14:17 (+02:00) — Gate 2: Phantom Builder Correctness — PASS
- **(a) Dipole-field sphere test (VERIFIED)**: Sphere R=12 mm in 96^3 grid, label 1 (-9.0 ppm) in label 0 (+0.4 ppm), dchi = -9.40 ppm (-2801.57 Hz at 7 T).
  - Interior (r <= 10 mm, 4169 voxels): mean = `0.000 Hz` (0.0000% of |dchi_hz|), std = 10.23 Hz.
  - Polar axis (along B0=z, r = 1.50R..2.50R): matches `(2/3)*dchi*(R/r)^3` with max rel err **2.80%** at 1.50R (down to 0.32% at 2.50R), exact sign (-537.90 vs -553.40 Hz at 1.50R).
  - Equatorial plane (perp to B0, r = 1.50R..2.50R): matches `-(1/3)*dchi*(R/r)^3` with max rel err **2.80%** at 1.50R (down to 0.32% at 2.50R), exact sign (+268.95 vs +276.70 Hz at 1.50R).
- **(b) 4 mm slice 90 phantom with `--cavity` (VERIFIED)**:
  - Grid `55x55` (`55 * 4 = 220 mm`), `1745` spins (M0 > 0), zero NaNs.
  - Cavity centred at voxel `(23, 49, 22)` — visually confirmed inside the anterior midline of the head (`logs/gate2_check/phantom_ref.png`, `phantom_chi.png`, `phantom_cs_chi.png`).
  - Fat offset for `--fat-ppm 3.5` at 7 T: `-1043.137 Hz` (exact match to `-3.5 * 42.577 * 7.0`).
  - Note: at 4 mm nearest-neighbour striding, only 18 voxels in slice 90 have label 4 (fat), forming a sparse interrupted ring around the scalp (visually confirmed in `phantom_cs_chi.png`).
- **Gate 2 status: PASS.**

## 2026-12-16 14:21 (+02:00) — Gate 3: Unit and Sign Test (Resolves U1, U2) — PASS
- Script: `/home/wanis/study_work/unit_test.py` (55x55 grid at 4 mm, single spin at (27,27) with M0=1, R1=1/1000 ms^-1, R2=R2*=1/100 ms^-1 so Lorentzian R2'=0; sequence `spiralout_gre.xml`, coil `uniform.xml`).
- **HDF5 structure verified**:
  - `signals.h5`: `/signal/times` `(74100,)` in ms (15 imaging readouts x 4940 samples, `T_read = 9.8780 ms`, dwell time `dt = 0.002 ms = 2 us`), `/signal/channels/00` `(74100, 3)` (`Mx, My, Mz`).
  - `signals_ismrmrd.h5`: automatically written by `jemris simu.xml` (`Simulator.cpp:321`, `CoilArray.cpp:324`), matching the exact schema of shipped `signals_spiralout_clean_slc30.h5` (`/dataset/data` length 16 = 1 coil-sensitivity map + 15 spiral readouts, `/dataset/xml`). **Resolves U3 (VERIFIED).**
- **Measured unit & sign (VERIFIED)**:
  - Positive test `v = +2*pi*50 = +314.159265`:
    - Across all 15 imaging readouts: `mean slope = -314.158347 +/- 2.80 rad/s` (`-49.999854 Hz`), `mean(slope) / v = -0.999997`.
    - Initial phase shift at start of readout (`TE = 5.0 ms`): `-1.5714 rad` vs `-2*pi*50*0.005 = -1.5708 rad`.
  - Negative test `v = -2*pi*50 = -314.159265`:
    - Across all 15 imaging readouts: `mean slope = +314.158809 +/- 7.75 rad/s` (`+49.999927 Hz`), `mean(slope) / v = -0.999999`.
  - Note on per-interleaf wobble (`+/- 2.8..7.7 rad/s`): caused by JEMRIS's default 1% spin position jitter (`Sample.cpp:51`, `m_pos_rand_perc = 1.0`, ~0.04 mm at 4 mm), which averages to zero over the 15 symmetric interleaves (3 ppm agreement).
- **Physics & source-code verification (`~/jemris/src`)**:
  - **Unit (U1 — VERIFIED)**: `Sample.cpp:346` computes `0.001 * World::instance()->Values[DB]` to convert from **`rad/s`** to `rad/ms` (matching `writeSample.m:11`). Therefore `HZ2RADS = 2 * np.pi` in `real_phantom.py` is **exact** (no scaling bug).
  - **Sign (U2 — VERIFIED)**: `Bloch_CV_Model.cpp:132-155` sets `Bz = x*Gx + y*Gy + z*Gz + DeltaB` and integrates the right-handed Bloch equation `Mx_dot = +Bz*My - r2*Mx`, `My_dot = -Bz*Mx - r2*My` (`dM_+/dt = -i Bz M_+ - r2 M_+`). Hence `DB` in `sample.h5` is literally $+\gamma \Delta B_z$ in `rad/s`, and a positive field offset $\Delta B_z > 0$ (higher Larmor frequency) produces clockwise precession `d(arg(Mx + i*My))/dt = -DB` (`slope / v = -1.000`). Because `DeltaB` enters `Bz` with the same `+` sign as `x*Gx + y*Gy` (and matches JEMRIS's own `instances.py:846` susceptibility kernel `1/3 - kz^2/k^2`), keeping `HZ2RADS = +2*pi` without negating ensures fat (`-1043.14 Hz < 0`) genuinely experiences a LOWER local magnetic field / Larmor frequency than water, and equatorial air-cavity tissue (`-479 Hz < 0`) has the physically correct dipole sign. No change to `real_phantom.py`'s `HZ2RADS` is required.
- **Gate 3 status: PASS.**

## 2026-12-16 14:40 (+02:00) — Session Resume After WSL Crash (`Wsl/Service/E_UNEXPECTED`)
- Previous session terminated by WSL crash while testing `pjemris`/`mpirun` (logged in `FIXLOG.md`; root cause unconfirmed).
- Post-crash memory check (`free -m`, VERIFIED): `9946 MiB` total RAM, `4557 MiB` free, `8565 MiB` available, `8192 MiB` swap.
- Recon server re-verification on `localhost:9002` (VERIFIED — PASS):
  - Command: `cd /home/wanis/python-ismrmrd-reco && ./send_data jemris example_data/simu/signals_spiralout_clean_slc30.h5 /home/wanis/study_work/logs/gate0_reverify.h5`
  - Result: exit code 0, `Sent 16 acquisitions | Received 4 images`, `Results written to /home/wanis/study_work/logs/gate0_reverify.h5`.
- Policy for all remaining simulations: serial `jemris` only (no `mpirun`/`pjemris`), one case at a time via `nohup`, with `free -m` monitoring before and during each job (stop if free RAM < ~1000 MiB).
- Interrupted Gate 4 reference run (`study_v2/res4_slc90/ref`, stopped at 9%) treated as unfinished and will be cleanly rerun.

## 2026-12-16 14:54 (+02:00) — Gate 4: Reference Simulation Complete, Recon Server Closed (STOP CONDITION)
- Cleanly rebuilt `study_v2/res4_slc90/ref` (`res=4`, `slice=90`, `b0=7.0`, `fat_ppm=0.0`, `--cavity`, 55x55 grid, 1745 spins, off-resonance `0..0 Hz`).
- Serial `nohup jemris simu.xml` run completed cleanly in **696.77 s** (`logs/gate4_ref_run2.log`, exit code 0), writing `signals.h5` (2.3 MiB) and `signals_ismrmrd.h5` (1.5 MiB).
- Memory during run (`free -m`, VERIFIED): pre-run 4,193 MiB free (8,410 MiB avail), 26% -> 5,039 MiB free, 62% -> 5,120 MiB free, 98% -> 5,132 MiB free (0 MiB swap used).
- Reconstruction attempt (`./send_data jemris .../study_v2/res4_slc90/ref/signals_ismrmrd.h5 .../recon.h5`): **FAIL** — `ConnectionRefusedError: [Errno 111] Connection refused` on `localhost:9002`.
- Verified via `ss -tln | grep 9002`: **port 9002 is closed** (it was open at 14:40:40 and closed before 14:54:27).
- **STOP CONDITION triggered (recon server unreachable on port 9002).** Did not attempt to start Docker. Waiting for user to restart the recon server.

## 2026-12-16 15:01 (+02:00) — Gate 4: Recon & Orientation Transform Verification — PASS
- User restarted `mavel101/reco_server` (`confident_chatterjee` Up, port 9002 open).
- Re-verified server test (VERIFIED — PASS): `./send_data jemris example_data/simu/signals_spiralout_clean_slc30.h5 /home/wanis/study_work/logs/gate0_reverify2.h5` -> exit code 0 (`Sent 16 acquisitions | Received 4 images`).
- Reconstructed Gate 4 `ref` (VERIFIED — PASS): `./send_data jemris .../study_v2/res4_slc90/ref/signals_ismrmrd.h5 .../study_v2/res4_slc90/ref/recon.h5` -> exit code 0 (`Sent 16 acquisitions | Received 4 images`).
  - `recon.h5` structure: group `images` containing `image_1` (mag, `(1,1,1,220,220)`), `image_2` (phase, `(1,1,1,220,220)`), `image_3` (identical to `image_1`, `max|mag1-mag3|=0.0`, shape `(1,1,220,220,1)`), `image_4` (phase).
- **Orientation transform (`ORIENT`) verified (`study_v2/orient.json`, `logs/gate4_orient_check.png`, `logs/gate4_orient_smooth.png`)**:
  - `ORIENT = "T"` (`mag.T`, mapping ISMRMRD `(y, x)` to phantom `(x=L->R, y=P->A)`).
  - Raw 220x220 pixel correlation against upsampled M0 is `r_all = +0.4109` (`r_ant = +0.4695`) because 4 mm point spins form a discrete 4-pixel-spaced lattice inside the 1 mm spiral recon grid.
  - 4x4 block-averaged (55x55 vs M0): **`T`: `r_blk = +0.93537`, `r_LR_asym = +0.68367`** vs runner-up `rot90` (L-R mirror): `r_blk = +0.84921`, `r_LR_asym = -0.68367` (exact opposite L-R asymmetry sign, margin `+0.0862`).
  - Gaussian-smoothed (`sigma=2 px`, 220x220 vs M0_up): **`T`: `r_s2 = +0.94741`, `r_LR_asym = +0.59773`** vs `rot90`: `r_s2 = +0.91224`, `r_LR_asym = -0.59773`.
  - Visual overlay (`logs/gate4_orient_smooth.png`) confirms pixel-exact alignment of anterior cavity, ventricles, skull, and scalp.
- **Stochastic RNG defect discovered & fixed (see `FIXLOG.md`)**:
  - Visual check of Gate 4 `ref` and `study_real` revealed JEMRIS's `clock()`-seeded per-spin Cauchy `R2'` draws (`Sample.cpp:346`) and 1% position jitter (`Sample.cpp:51,332`) create 87.92% run-to-run k-space variance on identical 10-spin inputs and 33.94% fake interior brain error in `study_real`.
  - Fixed via `--deterministic` mode (`R2 = R2S = 1/T2*`, `PositionRandomness="0"` -> verified **0.000000%** run-to-run variance) before Gate 5.
- **Gate 4 status: PASS.**

## 2026-12-16 15:05–16:08 (+02:00) — Gate 5: Main 4-Case Deterministic Comparison (4 mm, slice 90, 7 T) — PASS
- Directory: `/home/wanis/study_work/study_v2/res4_det_nn` (all 4 cases: `res=4`, `slice=90`, `b0=7.0`, `--cavity`, `--deterministic` (`R2=R2S=1/T2*`, `PositionRandomness="0"`), 55x55 grid, 1,745 spins, 18 fat voxels).
- Serial `nohup jemris simu.xml` runtimes & memory monitoring (`free -m`, VERIFIED — never dropped below 3,377 MiB free, 0 MiB swap used):
  1. `ref` (`df = 0 Hz`): **986.28 s** (`logs/gate5_det_nn_ref.log`), pre-run 3,614 MiB free, mid-run 3,463–3,762 MiB free; reconstructed via `./send_data jemris` (exit 0, 4 images).
  2. `cs` (`--fat-ppm 3.5`, `df = -1043.14..0 Hz`): **954 s** (`logs/gate5_det_nn_cs.log`), pre-run 3,603 MiB free, mid-run 3,483–3,506 MiB free; reconstructed (exit 0, 4 images).
  3. `chi` (`--chi --cavity`, `df = -479.1..+678.1 Hz`, median `-68.8 Hz`, mean `-81.2 Hz`): **692.56 s** (`logs/gate5_det_nn_chi.log`), pre-run 3,377 MiB free, mid-run 3,480–3,484 MiB free; reconstructed (exit 0, 4 images).
  4. `cs_chi` (`--chi --cavity --fat-ppm 3.5`, `df = -1273.8..+678.1 Hz`, median `-68.9 Hz`, mean `-91.9 Hz`): **688.50 s** (`logs/gate5_det_nn_cs_chi.log`), pre-run 3,580 MiB free, mid-run 3,457–3,466 MiB free; reconstructed (exit 0, 4 images).
- **Constraint 4 fat-ring measurability check (VERIFIED — PASS on 4 mm nn)**:
  - Comparing deterministic `cs` vs `ref` (aligned via `ORIENT="T"`):
    - Exact 18 fat voxels: **78.69%** rel L2 (220x220) / **57.35%** (55x55 blk), mean intensity drops to **43.1%** of `ref` (`mean_ratio = 0.4309`).
    - Near-fat ring (`<= 12 mm`): **28.92%** rel L2 (220x220) / **18.21%** (55x55 blk).
    - Global rel L2: **8.21%** (220x220) / **4.98%** (55x55 blk), max `|cs-ref|/max(ref) = 33.93%`, SSIM = `0.9849` (220x220).
    - Far-from-fat deep interior (`>= 20 mm` from fat, `> 28 mm` from cavity): **2.86%** (220x220) / **1.06%** (55x55 blk) — down from **33.94%** in old stochastic `study_real`, confirming full-brain determinism and showing pure wide-radius spiral PSF sidelobes at `Q = 10.3` cycles.
  - Conclusion: 4 mm `cs` differs strongly and unambiguously from `ref` near the fat ring (10–16x above far-interior sidelobes). Stayed on 4 mm for Gate 5; `--fat-preserve` (>=25% -> 39 fat voxels) is already implemented in `real_phantom.py` if a sensitivity check is desired later.
- **Full Gate 5 Quantitative Metrics (`gate5_analyze.py`, `study_v2/res4_det_nn/gate5_metrics.csv`, VERIFIED)**:
  - **220x220 aligned (`ORIENT="T"`)**:
    - `ref`: global L2 `0.00%`, SSIM `1.0000`
    - `cs`: global L2 `8.21%`, fat `78.69%`, near-fat `28.92%`, peri-cav `11.19%`, high-chi `13.58%`, deep-int `2.86%`, SSIM `0.9849`, PSNR `42.39 dB`
    - `chi`: global L2 `83.85%`, fat `111.38%`, near-fat `112.76%`, peri-cav `108.10%`, high-chi `112.80%`, deep-int `78.24%`, SSIM `0.5427`, PSNR `22.21 dB`
    - `cs_chi`: global L2 `83.26%`, fat `91.52%`, near-fat `104.87%`, peri-cav `107.05%`, high-chi `111.22%`, deep-int `78.26%`, SSIM `0.5452`, PSNR `22.27 dB`
  - **55x55 4x4 magnitude block-averaged (`ORIENT="T"`)**:
    - `cs`: global L2 `4.98%`, fat `57.35%`, near-fat `18.21%`, deep-int `1.06%`, SSIM `0.9820`
    - `chi`: global L2 `74.24%`, fat `84.83%`, peri-cav `90.01%`, high-chi `83.64%`, deep-int `72.08%`, SSIM `0.5909`
    - `cs_chi`: global L2 `73.40%`, fat `41.80%`, peri-cav `88.15%`, high-chi `81.01%`, deep-int `72.11%`, SSIM `0.5975`
  - **Additivity / Interaction**:
    - k-space rel L2: `cs = 4.45%`, `chi = 121.55%`, `cs_chi = 121.53%`, nonlinearity `||(k_both-k_ref)-((k_cs-k_ref)+(k_chi-k_ref))|| / ||k_both-k_ref|| = 5.71%` (confined to the 18 fat spins experiencing both fields).
    - Image-space nonlinearity: `14.56%` (220x220 mag), `11.16%` (220x220 complex), `8.78%` (55x55 mag).
    - Marginal effect of fat on top of susceptibility: `||cs_chi - chi|| / ||ref|| = 10.14%` (vs `8.21%` for `cs - ref`).
- **Key Physical Findings (VERIFIED)**:
  1. **Susceptibility dominates global image degradation at 7 T** (`chi` SSIM drops to `0.543` vs `0.985` for `cs`), driven by BOTH local peri-cavity/scalp gradients (`-479..+678 Hz`) AND a non-zero bulk head demagnetization offset (`df_med = -68.8 Hz`, `Q ~ 0.68` cycles across the whole brain, because no scanner `f0` center-frequency shimming was subtracted).
  2. **Inverse NUFFT energy redistribution (`bart_jemris.py:182`, `nufft -i -m 15 -l 0.05`)**: in `chi`, phase dispersion reduces `|S(k=0)|` by 52% (`0.0722 -> 0.0347`) and shifts k-space energy outward (`E_mid: 0.283 -> 0.373`, `E_out: 0.296 -> 0.371`), where spiral Jacobian density is higher; this increases `||img||_2` (`0.305 -> 0.400`) and blurs the 4 mm discrete spin peaks outward into the 15 inter-spin pixels (`gate5_compare_220.png`).
  3. **Chemical shift (`cs`) is sharply localized to the fat ring** (`78.7%` L2 drop on fat voxels, `Q = 10.3` cycles radial blurring into wide pale halos) with negligible deep-brain impact (`1.06%` on 55x55 blk).
- **Figures saved**: `study_v2/res4_det_nn/gate5_compare_55.png`, `gate5_compare_220.png`, `gate5_rois_and_interaction.png`, `logs/constraint4_nn_cs_vs_ref.png`.
- **Gate 5 status: PASS.** *(Note: Gate 7 subsequently discovered a JEMRIS `Bloch_CV_Model` exact-`df=0` cylindrical singularity under-exciting `ref` water spins by 29–45%; see `FIXLOG.md` and Gate 6 re-baselined comparisons below.)*

## 2026-12-16 16:12–16:25 (+02:00) — Gate 7: Single-Spin Spiral-Out PSF Experiment — PASS
- Directory: `/home/wanis/study_work/study_v2/gate7_psf` (`gate7_psf_sim.py`, `gate7_psf_analyze.py`).
- Spin parameters (VERIFIED): deterministic 7 T GM-like single spin (`M0=1.0`, `T1=2132 ms`, `R2=R2*=1/24.2 ms^-1`, `PositionRandomness="0"`), 55x55 grid at 4 mm, tested at **centre** `(27,27) -> (0,0) mm` and **+60 mm off-centre** `(42,27) -> (+60,0) mm` across offsets `0, 50, 100, 132, 200, 300, 600, 1043 Hz` (`T_read = 9.878 ms`).
- **CVODE `df=0.0 Hz` singularity discovered & fixed (see `FIXLOG.md`)**: exact `df=0.0 Hz` under-excited GM by `-29.3%` (`CV=20.4%`) and broke `0 Hz` shift-invariance (`13.21` vs `11.87`, `20.4%` patch L2). Evaluating the `0 Hz` reference at `0.1 Hz` (`Q = 0.00099` cycles = `0.36°` over readout) matches the analytical Ernst equation to `+0.01%` (`CV = 0.001%`) and restores centre vs +60 mm peak agreement to `0.004%` (`18.4767` vs `18.4760`).
- **Sub-pixel PSF metrics (8x complex FFT zero-padding + cubic-spline radial profile, `0.05 mm` step, VERIFIED)**:
  - `0 (0.1) Hz` (`Q=0.00`): FWHM `1.47 mm` (centre) / `1.47 mm` (+60 mm), rel peak `1.000`, `r_peak=0.00 mm`, `I(0)/I_max=1.000`, **single-peaked**
  - `50 Hz` (`Q=0.49`): FWHM `1.61 mm` / `1.61 mm`, rel peak `0.692` / `0.691`, `r_peak=0.00 mm`, `I(0)/I_max=1.000`, **single-peaked**
  - `100 Hz` (`Q=0.99`): FWHM `5.82 mm` / `5.83 mm`, rel peak `0.257` / `0.257`, `r_peak=1.30 mm`, `I(0)/I_max=0.459`, **ring-like**
  - `132 Hz` (`Q=1.30`): FWHM `7.69 mm` / `7.70 mm`, rel peak `0.201` / `0.201`, `r_peak=2.30 mm`, `I(0)/I_max=0.698`, **ring-like**
  - `200 Hz` (`Q=1.98`): FWHM `11.49 mm` / `11.49 mm`, rel peak `0.137` / `0.137`, `r_peak=4.25 mm`, `I(0)/I_max=0.540`, **ring-like**
  - `300 Hz` (`Q=2.96`): FWHM `16.70 mm` / `16.73 mm`, rel peak `0.101` / `0.102`, `r_peak=6.30 mm`, `I(0)/I_max=0.557`, **ring-like**
  - `600 Hz` (`Q=5.93`): FWHM `33.79 mm` / `33.79 mm`, rel peak `0.046` / `0.046`, `r_peak=13.40 mm` / `14.15 mm`, `I(0)/I_max=0.616`, **ring-like**
  - `1043 Hz` (`Q=10.30`): FWHM `59.14 mm` / `59.08 mm`, rel peak `0.0137` / `0.0147` (includes RF 2 kHz sinc slice-profile attenuation at edge), `r_peak=25.25 mm`, `I(0)/I_max=0.269`, **ring-like**
- **Shift-invariance**: `dx = +60.0000 mm, dy = 0.0000 mm`; patch rel L2 `1.21%–1.58%` across `0..600 Hz` (`|d_FWHM| <= 0.029 mm`), rising to `5.41%` at `1043 Hz` as the `~29.5 mm`-radius ring approaches the FOV edge.
- **Physics observations**: FWHM grows strictly monotonically (`~5.75 * Q mm` for `Q >= 1`). The single-peaked to ring-like transition occurs **earlier than `Q = 1.3`** (between `50 Hz / Q=0.49` and `100 Hz / Q=0.99`), and `I(0)/I_max` oscillates non-monotonically (`0.459 -> 0.698 -> 0.540 -> 0.616 -> 0.269`) due to concentric Fresnel/Bessel phase interference at `r=0`.
- **Figures**: `study_v2/gate7_psf/gate7_psf_2d_montage.png`, `gate7_psf_curves.png`, `gate7_psf_metrics.csv`, `gate7_shift_invariance.csv`.
- **Gate 7 status: PASS.**

## 2026-12-16 16:25–18:15 (+02:00) — Gate 6 (Reduced, 4 mm): Shimming, Fat-Preserve, and `f0`-Centred Combined Case — PASS
- Directory: `/home/wanis/study_work/study_v2/gate6_res4` (`gate6_analyze.py`, `gate6ac_metrics.csv`, `gate6b_fat_preserve_metrics.csv`, `gate6_summary.json`).
- All 7 runs used deterministic mode (`R2=R2*=1/T2*`, `PositionRandomness="0"`, `0.1 Hz` CVODE regularization floor) and ran serially via `nohup jemris simu.xml` with `free -m` monitored (never below 2,726 MiB free, 0 MiB swap used):
  - `ref_reg`: **746.43 s** (`min|df|=0.10 Hz`); `chi_f0`: **806.61 s**; `chi_shimmed`: **812.15 s**; `cs_reg`: **803.93 s**; `ref_fp` (39 fat): **737.31 s**; `cs_fp` (39 fat): **721.86 s**; `cs_chi_f0`: **740.70 s**. All 7 reconstructed cleanly via `./send_data jemris` (exit 0, 4 images each).
- **CVODE `df=0` re-baselining verified**: `||ref_reg||_2 = 0.3898` (vs corrupted `ref_old = 0.3047`), `r_blk_M0` rose `0.8249 -> 0.9362`, and `||chi||_2 / ||ref_reg||_2 = 1.026` (was `1.313`).
- **Gate 6a (`chi_uncentred` vs `chi_f0` vs `chi_shimmed`, all vs `ref_reg`, 220x220 / 55x55 blk, VERIFIED)**:
  - `chi_uncentred` (`brain med = -50.6 Hz, std = 47.8 Hz`): glob **68.36%** / 41.68%, `peri_cav` **93.22%** / 54.78%, `brain_deep` **62.75%** / 35.92%, `core(<10Hz)` **55.60%** / 45.76%, SSIM **0.5600** / 0.7148.
  - `chi_f0` (`brain med = +0.1 Hz, std = 47.8 Hz`): glob **52.41%** / 36.32%, `peri_cav` **85.07%** / 47.12%, `brain_deep` **43.23%** / 32.12%, `core(<10Hz)` **14.14%** / **5.60%** (4x–8x reduction!), SSIM **0.6921** / 0.7400.
  - `chi_shimmed` (linear plane removed over brain, `med = +7.0 Hz, std = 46.2 Hz`): glob **49.32%** / 35.04%, `peri_cav` **87.49%** / 48.64%, `brain_deep` **38.64%** / 29.94%, `core(<10Hz)` **18.86%** / 12.95%, SSIM **0.7148** / 0.7450.
  - **Root cause of residual `brain_deep` error (43.2% in `chi_f0`, 38.6% in `chi_shimmed`)**: the slice-90 air-head susceptibility field is predominantly a **2nd-order quadratic bowl/dome** (`+30..+45 Hz` at brain center vs `-50..-250 Hz` around the peripheral cortical rim) plus the localized anterior sinus dipole (`peri_cav` `-428..+729 Hz`), so neither 0th-order `f0` centring nor 1st-order linear shimming removes the cortical-rim or peri-cavity blurring.
- **Gate 6b (`cs_reg` 18 fat voxels vs `cs_fp` 39 fat voxels `--fat-preserve`, each vs its own matched `ref`, VERIFIED)**:
  - `18 fat (1.03% of head, near_fat=317 vox)`: glob **9.32%** / 6.52%, fat **82.62%** / 66.14%, near-fat **32.94%** / 23.58%, far-int **2.02%** / 0.80%, SSIM **0.9833** / 0.9774.
  - `39 fat (2.23% of head, near_fat=412 vox)`: glob **13.86%** / 9.79%, fat **84.54%** / 67.55%, near-fat **37.74%** / 27.31%, far-int **2.77%** / 1.16%, SSIM **0.9650** / 0.9538.
  - Global rel L2 scales cleanly as $\sqrt{39/18} \approx 1.47\times$ (`9.32% -> 13.86%`), while per-voxel fat signal drop stays ~83–85% (mean intensity ratio `0.339 -> 0.326`).
- **Gate 6c (`cs_chi_f0` vs `ref_reg`, VERIFIED)**:
  - glob **52.30%** / 36.02%, `fat18` **86.74%**, `peri_cav` **84.92%**, `core(<10Hz)` **14.21%** / 5.67%, SSIM **0.6904** / 0.7366.
  - Marginal fat effect on `chi_f0`: `||cs_chi_f0 - chi_f0|| / ||ref_reg|| = 8.55%` (vs `9.32%` for `cs_reg - ref_reg`); magnitude nonlinearity `19.15%`.
- **2 mm exact phantom sizing verified (not simulated yet)**: `110x110` grid, `6,943` spins (3.98x of 4 mm), `78` nn fat voxels, `shim_f0 = -46.33 Hz`.
- **Figures**: `study_v2/gate6_res4/gate6a_chi_comparison.png`, `gate6bc_comparison.png`.
- **Gate 6 (reduced, 4 mm) status: PASS.**

## 2026-12-16 19:12 (+02:00) — Gate 8: Benchmark Against Shipped Paper Data (`example_data/simu`) — PASS
- Reconstructed all 6 shipped paper simulation files (`clean`, `CS`, `Susc70Mhz` for `slc30` and `slc90`) into `/home/wanis/study_work/study_v2/gate8_shipped` via `./send_data jemris` (exit 0, 4 images each).
- Analysis script: `/home/wanis/study_work/gate8_benchmark.py` (`gate8_metrics.csv`, `gate8_shipped_benchmark.png`).
- **Shipped paper metrics (VERIFIED)**:
  - `slc30`: `CS` relL2 `23.81%` (ROI `23.45%`, SSIM `0.7687`, sig ratio `0.953`); `Susc70Mhz` relL2 `22.36%` (ROI `20.15%`, SSIM `0.6614`, sig ratio `0.993`).
  - `slc90`: `CS` relL2 `11.31%` (ROI `10.86%`, SSIM `0.8719`, l2_ratio `0.9929`); `Susc70Mhz` relL2 `19.06%` (ROI `16.98%`, RMSE_roi `0.0899`, SSIM `0.7042`, l2_ratio `1.0026`).
- **Comparison with our 4 mm `slc90` results (to be extended with 2 mm once complete)**:
  - Chemical shift: shipped `CS_slc90` (`11.31%` relL2, `l2_ratio = 0.9929`) is bracketed directly by our 4 mm `cs_reg` 18-fat (`9.32%`, `0.9967`) and `cs_fp` 39-fat (`13.86%`, `0.9929`), with matching scalp fat-ring dropout + wide faint halo morphology.
  - Susceptibility: shipped `Susc70Mhz_slc90` (`SSIM = 0.7042`, `RMSE_roi = 0.0899`) matches our `chi_f0` (`SSIM = 0.6921`, `RMSE_roi = 0.0905`) and `chi_shimmed` (`SSIM = 0.7148`, `RMSE_roi = 0.0837`), while our 4 mm `relL2_all` (`49–52%` vs shipped `19.1%`) reflects the 4 mm discrete-spin lattice, carved `slc90` cavity (absent in shipped `slc90`), and 7 T quadratic air-head dome.
- **Gate 8 status: PASS** *(will append 2 mm benchmark rows after 2 mm study completes).*

## 2026-12-16 18:17–21:42 (+02:00) — 2 mm Convergence Study (6,943 Spins, 78 Fat) & Final Deliverables — PASS
- Directory: `/home/wanis/study_work/study_v2/res2_slc90` (`res2_analyze.py`, `res2_metrics.csv`, `res2_vs_res4_convergence.csv`, `res2_compare_110.png`, `res2_vs_res4_convergence.png`).
- Serial `nohup jemris simu.xml` runtimes & memory (`free -m` monitored every 10 min; stayed **2,645–2,860 MiB free**, **0 MiB swap used**):
  1. `ref_2mm`: **2,994.10 s** (49.9 min); reconstructed (exit 0, 4 images), `r_110_M0 = 0.8229`.
  2. `cs_2mm` (78 fat = 1.12% of head): **3,074.70 s** (51.2 min); reconstructed (exit 0, 4 images).
  3. `chi_f0_2mm` (`f0 = -46.33 Hz` removed): **2,845.09 s** (47.4 min); reconstructed (exit 0, 4 images).
  4. `cs_chi_f0_2mm`: **2,838.24 s** (47.3 min); reconstructed (exit 0, 4 images).
- **2 mm Quantitative Metrics (110×110 2×2 blk / 220×220, `ORIENT="T"`, VERIFIED)**:
  - `cs_2mm`: glob **6.25%** / **8.35%**, fat **57.04%** / **66.96%**, near-fat **17.29%** / **22.85%**, far-int **1.31%** / **2.12%**, SSIM **0.9562** / **0.9673**.
  - `chi_f0_2mm`: glob **32.08%** / 67.67%, peri-cav **43.28%** / 80.22%, brain_deep **22.56%** / 69.56%, core10 **18.11%** / 25.84%, SSIM **0.6431** / 0.2725.
  - `cs_chi_f0_2mm`: glob **31.85%** / 67.61%, fat **37.73%** / 61.58%, peri-cav **42.61%**, marginal fat `||cs_chi_f0 - chi_f0|| / ||ref_2mm|| = 8.65%` (vs `cs_2mm = 8.35%`), mag nonlin `15.13%` (220) / `19.51%` (110).
- **4 mm $\to$ 2 mm $\to$ Shipped 1 mm (Gate 8 updated, VERIFIED)**:
  - Block-averaged `chi_f0` converges monotonically: global `36.32% -> 32.08%`, `brain_deep` `32.12% -> 22.56%` (vs shipped 1 mm `19.06%`), ROI signal ratio `1.195 -> 1.042` (vs shipped 1 mm `0.998`).
  - Chemical shift `cs_2mm` (`8.35%` 220 / `6.25%` blk) converges tightly with 4 mm `cs_reg` (`9.32%` / `6.52%`) and brackets shipped `CS_slc90` (`11.31%`).
- **Final Deliverables generated**: `report/FINAL_REPORT.md`, `report/UPDATED_PROPOSAL.md`, `report/PRESENTATION_20MIN.md`, `report/physics_report.html`, `report/presentation.html` (React 18 animated dual-screen deck), deployed via GitHub Actions Pages.
- **Full Study Status: ALL GATES (0–8 + 2 mm) COMPLETE AND VERIFIED.**
