# Updated Study Proposal — 7 T Spiral-Out Off-Resonance Physics & Mitigation Roadmap

**Updated**: 2026-12-16 (incorporating verified findings from Gates 0–8 and 2 mm convergence)

---

## 1. Motivation & Core Physics Objective
Ultra-high-field (7 T) 2D spiral-out GRE MRI achieves rapid k-space coverage and high SNR, but suffers severe off-resonance blurring from two physical sources that scale linearly with $B_0$:
1. **Aliphatic fat chemical shift**: $-3.5\text{ ppm} \approx -1,043.1\text{ Hz}$ at 7 T ($Q = |\Delta f|\,T_{\text{read}} = 10.30$ cycles over $T_{\text{read}} = 9.878\text{ ms}$).
2. **Macroscopic 3D air-tissue magnetic susceptibility**: $\Delta B / B_0 = \text{IFFT}_{3\text{D}}[(1/3 - k_z^2/k^2)\,\text{FFT}_{3\text{D}}(\chi)]$ producing both a bulk head demagnetization offset ($-46$ to $-51\text{ Hz}$) and strong $\ge 2\text{nd}$-order gradients around the cortical rim and frontal air sinuses ($-667$ to $+729\text{ Hz}$).

This updated proposal revises our original methodology based on **four empirical discoveries** verified during Gates 0–8.

---

## 2. Methodological Revisions Driven by Empirical Findings

### Revision 1 — Spiral PSF Disk-to-Ring Transition (Gate 7)
- **Original expectation**: Textbook constant-angular-velocity Archimedean spiral theory predicts a disk-to-ring transition near $Q \approx 1.3$ ($\sim 132\text{ Hz}$ for $T_{\text{read}} = 9.878\text{ ms}$).
- **Verified finding**: In our actual slew-rate-limited, 15-interleaf `spiralout_gre.xml` sequence reconstructed with BART `nufft -i -m 15 -l 0.05`, the single-peaked PSF splits into a **hollow ring earlier than $Q = 1.3$** — specifically **between 50 Hz ($Q = 0.49$, single-peaked, $I(0)/I_{\max} = 1.000$) and 100 Hz ($Q = 0.99$, ring-like, $r_{\text{peak}} = 1.30\text{ mm}$, $I(0)/I_{\max} = 0.459$)**. Outer FWHM grows strictly linearly at $\approx 5.75\,Q\text{ mm}$ for $Q \ge 1$ (`5.82 mm` at 100 Hz $\to$ `59.14 mm` at 1,043 Hz), while $I(0)/I_{\max}$ oscillates non-monotonically (`0.459 -> 0.698 -> 0.540 -> 0.616 -> 0.269`) from Fresnel/Bessel interference.
- **Proposal update**: Off-resonance tolerance budgets for 7 T spiral-out protocols must target **$|\Delta f| \lesssim 50\text{ Hz}$ ($Q \lesssim 0.5$)** rather than $Q \approx 1.3$, because by $Q = 1.0$ peak signal has already fallen to **25.7%** and blur diameter exceeds **5.8 mm**.

### Revision 2 — Mandatory Fixes for Two JEMRIS 2.9.2 Solver Defects (`FIXLOG.md`)
All future Bloch simulations using JEMRIS 2.9.2 (`Bloch_CV_Model`) must enforce two verified numerical guards (`--deterministic` in `real_phantom.py`):
1. **Eliminate stochastic per-spin Cauchy $R_2'$ RNG & position jitter** (`Sample.cpp:332-346`, `Sample.h:424`): With 1 spin/voxel and $R_2^* > R_2$, JEMRIS draws a `clock()`-seeded Cauchy kick $\tan(\pi(u-0.5))(R_2^* - R_2)$ per spin plus 1% position jitter, injecting **87.92%** run-to-run k-space variance on identical 10-spin inputs (and 33.94% fake interior brain error). Setting `R2 = R2* = 1/T2*` and `PositionRandomness="0"` reduces run-to-run error to **0.000000%**.
2. **Eliminate exact-$\Delta f = 0.0\text{ Hz}$ cylindrical-coordinate singularity** (`Bloch_CV_Model.cpp:158-159`): When $M_{xy}$ decays to $\ll \text{ATOL1}$ over `TR = 1000 ms`, exact `df = 0.0 Hz` hits the clamped `1/max(Mxy, ATOL1)` phase derivative during excitation, under-exciting GM by **-29.3%**, WM by **-37.5%**, fat by **-33.5%**, and skin by **-44.8%** (interleaf CV 20–34%). Enforcing a `0.1 Hz` regularization floor (`|df| < 0.1 Hz -> +0.1 Hz`, $Q = 0.00099$ cycles = $0.36^\circ$) recovers the analytical Ernst equation to **0.00–0.01%** (`CV = 0.001%`).

### Revision 3 — Dephasing Correction & Intravoxel Modeling Roadmap
- **Current verified baseline**: Setting `R2 = R2* = 1/T2*` with 1 isochromat/voxel provides an exact, deterministic **macro-scale GRE $T_2^*$ envelope** without random Cauchy noise, **but intentionally omits macroscopic intravoxel dephasing** (sub-voxel phase dispersion across steep $\nabla B_0$ gradients near air cavities and through-slice $\partial B_0 / \partial z$).
- **Proposed next-stage dephasing upgrades**:
  1. **Analytical intravoxel dephasing weighting**: Compute $|\nabla \Delta f|$ from the 1.0 mm 3D dipole field and apply per-voxel sinc/Gaussian echo-time attenuation $\text{sinc}(\gamma G_z \Delta z\,t/2)$ or effective $R_{2,\text{eff}}^* = R_2^* + \gamma |\nabla B_0|\,\Delta r$ to capture sinus dropout without requiring 100+ sub-voxel spins.
  2. **1.0 mm continuous-grid validation**: Our 4 mm $\to$ 2 mm convergence study showed block-averaged `chi_f0` global L2 dropping `36.3% -> 32.1%` (`brain_deep` `32.1% -> 22.6%`, signal ratio `1.195 -> 1.042` vs shipped 1 mm `0.998`), confirming that 2 mm captures clinical anatomy cleanly while 1 mm eliminates the remaining 2-pixel discrete spin lattice (estimated ~3.3 h/case serially on 27,960 spins, or fast GPU Bloch solver).

### Revision 4 — Shimming & Reconstruction Mitigation Priorities
- **Finding from Gate 6a**: 0th-order `f0`-centring rescues the central brain core (`<10 Hz`) by **4–8×**, whereas 1st-order linear shimming adds only marginal benefit (`std: 47.8 -> 46.2 Hz`, global `52.4% -> 49.3%`) because the slice-90 susceptibility field is a **2nd-order quadratic dome** plus a **localized frontal sinus dipole** (`peri_cav = 43.3%` at 2 mm / `85.1%` at 4 mm).
- **Proposed mitigation experiments**:
  1. **2nd/3rd-order spherical-harmonic shimming** (targeting the quadratic dome) combined with **multi-frequency / time-segmented conjugate-phase or model-based $B_0$-corrected reconstruction** (e.g., PowerGrid / BART with measured 3D $B_0$ map).
  2. **Fat suppression (`FatSat` / water-only spectral-spatial excitation)**: Essential at 7 T because `-1,043 Hz` fat smears into a 59 mm-diameter ring whose global impact scales as $\sqrt{N_{\text{fat}}}$ (`8.4–13.9%` at `slc90`, reaching `23.8%` in retro-orbital fat at `slc30` in shipped paper data).
