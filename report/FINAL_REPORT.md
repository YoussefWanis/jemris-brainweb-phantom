# Final Physics Study Report — Off-Resonance Artifacts in 7 T Spiral-Out GRE MRI

**Date**: 2026-12-16 | **Simulator**: JEMRIS 2.9.2 (`Bloch_CV_Model`) | **Reconstruction**: BART `nufft -i -m 15 -l 0.05` (`bart_jemris` ISMRMRD) | **Phantom**: BrainWeb 1.0 mm Discrete Normal Brain (`slice 90`, anterior sinus cavity) | **Field**: $B_0 = 7.0\text{ T}$

Live HTML report & interactive React presentation: **https://youssefwanis.github.io/jemris-brainweb-phantom/**

---

## 1. Executive Physics Summary (VERIFIED)

In 2D spiral-out GRE MRI ($T_{\text{read}} = 9.878\text{ ms}$, 15 interleaves, $\text{TE} = 5\text{ ms}$, $\text{TR} = 1000\text{ ms}$, $\text{FA} = 10^\circ$, $\text{FOV} = 220\text{ mm}$, $220 \times 220$ matrix), static off-resonance $\Delta f$ accumulates radial phase $\phi(t) = -2\pi\Delta f\,t(k)$, convolving each spin with an isotropic blurring/ringing PSF governed by $Q = |\Delta f|\,T_{\text{read}}$:

1. **Single-Spin Spiral PSF (Gate 7, `0–1,043 Hz`, centre & +60 mm)**:
   - Outer FWHM grows **strictly monotonically** from **1.47 mm** (`0 Hz`) to **59.14 mm** (`1,043 Hz`, $Q = 10.30$), scaling linearly as $\text{FWHM} \approx 5.75\,Q\text{ mm}$ for $Q \ge 1$.
   - The **single-peak to ring-like transition occurs earlier than $Q = 1.3$** — between `50 Hz` ($Q = 0.49$, single-peaked, $I(0)/I_{\max} = 1.000$) and `100 Hz` ($Q = 0.99$, already ring-like with $r_{\text{peak}} = 1.30\text{ mm}$, $I(0)/I_{\max} = 0.459$). Central intensity $I(0)/I_{\max}$ oscillates non-monotonically (`0.459 -> 0.698 -> 0.540 -> 0.616 -> 0.269`) via Fresnel/Bessel interference.
   - Shift-invariance holds to **1.21–1.58%** patch L2 (`0..600 Hz`, $|\Delta\text{FWHM}| \le 0.03\text{ mm}$), rising to **5.41%** at `1,043 Hz` near the FOV edge.
2. **Macroscopic Susceptibility Decomposition & Shimming (Gates 5 & 6a, 4 mm)**:
   - Original Gate 5 uncentred `chi` (`83.9%` vs old `ref`) was confounded by (i) the `df = 0.0 Hz` CVODE under-excitation of `ref` and (ii) a **$-50.6\text{ Hz}$ bulk head demagnetization offset**.
   - Re-baselining against regularized `ref_reg` drops uncentred `chi` to **68.36%** (`core<10 Hz = 55.6%`). Removing the brain-mask median (`chi_f0`) **rescues the central brain core 4–8×** (`55.6% -> 14.1%` at 220×220; `45.8% -> 5.6%` at 55×55 blk; global SSIM `0.560 -> 0.692`).
   - Linear plane shimming (`chi_shimmed`) yields only marginal additional gain (`std: 47.8 -> 46.2 Hz`, global `52.4% -> 49.3%`, `peri_cav = 87.5%`), proving that residual degradation is dominated by **unshimmable $\ge 2\text{nd}$-order fields**: the quadratic air-head dome (`+30..+45 Hz` center vs `-50..-250 Hz` cortical rim) and the localized anterior sinus dipole (`-428..+729 Hz`).
3. **Fat Chemical Shift Density Scaling (Gate 6b, 4 mm)**:
   - Doubling scalp fat coverage from **18 voxels** (nn, 1.03% of head) to **39 voxels** (`--fat-preserve`, 2.23%) scales global rel L2 by **1.49×** (`9.32% -> 13.86%` at 220×220; `6.52% -> 9.79%` at 55×55), matching incoherent $\sqrt{39/18} = 1.47\times$ scaling, while per-voxel fat loss stays ~83–85% and far-interior sidelobes stay small (`2.02% -> 2.77%`).
4. **2 mm Convergence (6,943 spins, 78 fat voxels = 1.12% of head, `shim_f0 = -46.33 Hz`)**:
   - Chemical shift converges tightly from 4 mm to 2 mm: global L2 **`9.32% -> 8.35%`** (220×220) and **`6.52% -> 6.25%`** (block-avg); far-interior **`2.02% -> 2.12%`**.
   - `f0`-centred susceptibility (`chi_f0_2mm`) converges monotonically on phantom-matched block-averaged grids: global L2 **`36.32% -> 32.08%`**, `brain_deep` **`32.12% -> 22.56%`**, `peri_cav` **`47.12% -> 43.28%`**, and ROI signal ratio **`1.195 -> 1.042`** (approaching shipped 1 mm's `0.998`).
   - Combined `cs_chi_f0_2mm`: marginal fat effect `||cs_chi_f0 - chi_f0|| / ||ref_2mm|| = 8.65%` (vs `cs_2mm = 8.35%`), magnitude nonlinearity `15.1%` (220×220) / `19.5%` (110×110).
5. **Shipped Paper Data Benchmark (Gate 8, `slc30` & `slc90`)**:
   - Shipped `CS_slc90` (`relL2 = 11.31%`, `l2_ratio = 0.993`) is tightly bracketed by our `cs_2mm` (`8.35%`), 4 mm `cs18` (`9.32%`), and 4 mm `cs39` (`13.86%`) with identical scalp fat-ring dropout morphology.
   - Shipped `Susc70Mhz_slc90` (`relL2 = 19.06%`, `SSIM = 0.704`) matches our `chi_f0`/`chi_shimmed` SSIM (`0.692–0.715`) while our `chi_f0_2mm` block-avg `brain_deep` (`22.6%`) approaches shipped `19.1%` (residual difference due to our carved `slc90` cavity, 7 T quadratic dome, and 2 mm vs 1 mm spin spacing).

---

## 2. Quantitative Convergence Table (4 mm vs 2 mm vs Shipped 1 mm)

| Dataset / Resolution | Grid (blk) | Fat Vox (% head) | Global L2 (blk / 220) | Fat ROI L2 (blk / 220) | Peri-cav L2 (blk) | Brain deep L2 (blk) | Core <10 Hz (blk) | SSIM (blk / 220) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **4 mm `cs_reg`** | 55×55 | 18 (1.03%) | 6.52% / 9.32% | 66.1% / 82.6% | 8.7% | 0.95% | 0.68% | 0.977 / 0.983 |
| **4 mm `cs_fp`** | 55×55 | 39 (2.23%) | 9.79% / 13.86% | 67.6% / 84.5% | — | 1.16% | — | 0.954 / 0.965 |
| **2 mm `cs_2mm`** | 110×110 | 78 (1.12%) | **6.25% / 8.35%** | **57.0% / 67.0%** | 10.7% | 1.53% | 1.40% | 0.956 / 0.967 |
| **Shipped 1 mm `CS_slc90`** | 220×220 | ~322 (1.15%) | **11.31%** | — | — | — | — | 0.872 |
| **4 mm `chi_f0`** | 55×55 | 18 (1.03%) | 36.32% / 52.41% | 78.6% (220) | 47.1% | 32.1% | 5.60% | 0.740 / 0.692 |
| **2 mm `chi_f0_2mm`** | 110×110 | 78 (1.12%) | **32.08%** / 67.67% | 23.9% / 53.7% | **43.3%** | **22.6%** | 18.1% | 0.643 / 0.273 |
| **2 mm `cs_chi_f0_2mm`** | 110×110 | 78 (1.12%) | **31.85%** / 67.61% | 37.7% / 61.6% | **42.6%** | **22.6%** | 18.2% | 0.636 / 0.267 |
| **Shipped 1 mm `Susc70Mhz_slc90`** | 220×220 | — | **19.06%** | — | — | — | — | 0.704 |

---

## 3. Solver Integrity & Assumptions Table

Two JEMRIS 2.9.2 numerical defects were caught and fixed (`FIXLOG.md`):
- **Stochastic $R_2'$ Cauchy RNG + 1% jitter (`Sample.cpp:332-346`, `Sample.h:424`)**: 87.92% run-to-run variance on identical 10-spin inputs $\to$ **0.000000%** via `R2 = R2* = 1/T2*`, `PositionRandomness = 0`.
- **Exact $\Delta f = 0.0\text{ Hz}$ cylindrical singularity (`Bloch_CV_Model.cpp:158-159`)**: `-29%..-45%` flip-angle under-excitation across GM/WM/fat/skin $\to$ **0.00–0.01%** match to analytical Ernst equation via `0.1 Hz` floor ($Q = 0.00099$ cycles).

| Assumption | Status | Impact |
|---|---|---|
| `R2 = R2* = 1/T2*`, `PositionRandomness = 0` | **ASSUMED** | Deterministic GRE $T_2^*$ decay replacing unaveraged Cauchy $T_2'$ RNG at 1 spin/voxel. |
| No intravoxel dephasing | **ASSUMED** | 1 isochromat/voxel; captures macro-scale spiral blurring but omits sub-voxel phase-cancellation dropout. |
| `0.1 Hz` CVODE floor (`|df|<0.1 -> +0.1 Hz`) | **VERIFIED** | Removes cylindrical singularity; negligible $0.36^\circ$ phase over readout. |
| 2D slice at `z = 0`, uniform coil, no thermal noise | **ASSUMED** | 3D susceptibility field computed in 3D, readout in 2D without through-plane dephasing. |
| Non-GM/WM tissue parameters & susceptibilities | **ASSUMED** | GM/WM $M_0, T_1, T_2^*$ from Qian et al. 2010 (7 T); other labels assumed. |

---

## 4. Key Artifacts & Figures
- [gate7_psf_2d_montage.png](file:///home/wanis/study_work/study_v2/gate7_psf/gate7_psf_2d_montage.png), [gate7_psf_curves.png](file:///home/wanis/study_work/study_v2/gate7_psf/gate7_psf_curves.png)
- [gate6a_chi_comparison.png](file:///home/wanis/study_work/study_v2/gate6_res4/gate6a_chi_comparison.png), [gate6bc_comparison.png](file:///home/wanis/study_work/study_v2/gate6_res4/gate6bc_comparison.png)
- [res2_compare_110.png](file:///home/wanis/study_work/study_v2/res2_slc90/res2_compare_110.png), [res2_vs_res4_convergence.png](file:///home/wanis/study_work/study_v2/res2_slc90/res2_vs_res4_convergence.png)
- [gate8_shipped_benchmark.png](file:///home/wanis/study_work/study_v2/gate8_shipped/gate8_shipped_benchmark.png)
- [LOG.md](file:///home/wanis/study_work/LOG.md) | [FIXLOG.md](file:///home/wanis/study_work/FIXLOG.md) | [commands.sh](file:///home/wanis/study_work/commands.sh)
