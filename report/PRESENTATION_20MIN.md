# 20-Minute Presentation Prep — 7 T Spiral-Out MRI Off-Resonance Physics

**Target duration**: 20 minutes (14 slides: ~4 min physics setup, **~12 min verified results**, ~4 min limitations/roadmap & Q&A).
**Interactive Dual-Screen Deck**: Open `https://youssefwanis.github.io/jemris-brainweb-phantom/presentation.html` on the projector (`F` for fullscreen), press **`P`** to pop out the synchronized Presenter View on your laptop screen, and use **Right Arrow (`→`)** to advance both screens together.

---

## Timing Budget Overview

| Slides | Section | Time | Focus |
|---|---|---:|---|
| 1–3 | Motivation, Spiral-Out Physics ($Q = \Delta f\,T_{\text{read}}$), & 3D Dipole Model | 4.0 min | Setup |
| 4 | Simulation Integrity: Two JEMRIS Solver Catches (`FIXLOG`) | 1.5 min | Rigor |
| 5–6 | **Result 1 (Gate 7)**: Spiral-Out PSF Ring Evolution & Shift-Invariance | 3.0 min | **Results** |
| 7–8 | **Result 2 (Gate 6a)**: Susceptibility Decomposition & Shimming Physics | 3.0 min | **Results** |
| 9 | **Result 3 (Gate 6b/6c)**: Fat Density Scaling ($\sqrt{N}$) & Combined Interaction | 2.0 min | **Results** |
| 10–11 | **Result 4 (2 mm Convergence)**: 4 mm $\to$ 2 mm Quantitative & Visual Convergence | 2.5 min | **Results** |
| 12 | **Result 5 (Gate 8)**: Benchmark Against Shipped 1 mm Paper Data | 2.0 min | **Results** |
| 13–14 | Assumptions, Dephasing Roadmap, & Takeaways / Q&A | 2.0 min | Synthesis |
| **Total** | **14 Slides** | **20.0 min** | **~62% on Results** |

---

## Slide-by-Slide Speaker Notes

### Slide 1 — Title: Off-Resonance Physics in 7 T Spiral-Out GRE MRI (0:30)
- **Visual**: Clean hero with 7 T parameters ($T_{\text{read}} = 9.878\text{ ms}$, 15 interleaves, BrainWeb + JEMRIS + BART).
- **Talking point**: Frame the core physics question: *How do chemical shift ($-1,043\text{ Hz}$) and 3D macroscopic susceptibility degrade 7 T spiral-out GRE images, how much can shimming rescue, and how do our simulations compare against shipped 1 mm paper data?*

### Slide 2 — Why Spiral-Out Off-Resonance Blurs Radially (1:45)
- **Visual**: **Interactive Animated Spiral-Out k-Space + Rotating Phasor Canvas** (slide $\Delta f$ live from 0 to 1,043 Hz!).
- **Talking point**: Contrast Cartesian (1D shift) with spiral-out: $t(k)$ grows monotonically with $|k|$, so $e^{-i 2\pi \Delta f t(k)}$ is a radially varying phase filter in k-space. Highlight $Q = |\Delta f|\,T_{\text{read}}$: `101 Hz -> 1 cycle`, `132 Hz -> 1.3 cycles`, `1,043 Hz -> 10.3 cycles`.

### Slide 3 — 3D BrainWeb Anatomy & Fourier Dipole Susceptibility (1:45)
- **Visual**: Animated dipole lobe diagram ($1/3 - \cos^2\theta$) + `phantom_cs_chi.png` + sphere test verification (`0.000 Hz` interior, `0.32–2.80%` exterior accuracy).
- **Talking point**: We compute the field in full 3D before slicing at `z = 90` with an anterior frontal-sinus air cavity. Emphasize that a non-spherical head produces BOTH a bulk `f0` shift (`-50.6 Hz`) and curved higher-order fields.

### Slide 4 — Ensuring Pure Physics: Two JEMRIS Solver Fixes (1:30)
- **Visual**: 5-tissue Ernst accuracy table (`-29..-45%` $\to$ `0.00–0.01%`) + 10-spin repeatability bar (`87.9% -> 0.00%`).
- **Talking point**: Briefly show why our results are trustworthy: we caught and fixed (1) per-spin stochastic Cauchy $R_2'$ RNG (87.9% variance $\to$ 0.00%) and (2) the exact-$\Delta f = 0$ cylindrical-coordinate singularity (`Bloch_CV_Model.cpp:158-159`), verified against the exact analytical Ernst equation.

### Slide 5 — RESULT 1a (Gate 7): Spiral-Out PSF Evolution 0–1,043 Hz (1:30)
- **Visual**: `gate7_psf_2d_montage.png` + interactive offset selector (`0..1043 Hz`).
- **Talking point**: Walk across the 8 offsets: `0 Hz` (`1.47 mm`), `50 Hz` (`1.61 mm`, single-peaked), `100 Hz` (`5.82 mm`, **already a hollow ring!**), up to `1,043 Hz` (**59.14 mm** ring, peak dropped to `1.4%` including 2 kHz sinc RF roll-off).

### Slide 6 — RESULT 1b (Gate 7): Earlier-Than-$Q=1.3$ Ring Onset & Shift-Invariance (1:30)
- **Visual**: `gate7_psf_curves.png` (FWHM vs $Q$ and $I(0)/I_{\max}$ vs $Q$).
- **Talking point**: Highlight two key empirical findings: (1) FWHM grows strictly linearly at **~5.75 mm per cycle** for $Q \ge 1$; (2) the disk-to-ring transition happens **between $Q = 0.49$ and $Q = 0.99$**, earlier than the idealized $Q = 1.3$ rule, with Fresnel/Bessel central oscillations (`0.459 -> 0.698 -> 0.540`). Centre vs +60 mm shift-invariance holds to **1.2–1.6% L2** through `600 Hz`.

### Slide 7 — RESULT 2a (Gate 6a): Decomposing 7 T Susceptibility & `f0` Rescue (1:30)
- **Visual**: `gate6a_chi_comparison.png` + interactive `Uncentred / f0 / Shimmed` toggle.
- **Talking point**: Uncentred `chi` (`68.4%` global, `55.6%` central brain core) was heavily confounded by the `-50.6 Hz` bulk head demagnetization shift. Subtracting the brain-mask median (`chi_f0`) **cuts central brain-core (`<10 Hz`) error 4–8×** (`55.6% -> 14.1%` at 220×220; `45.8% -> 5.6%` at 55×55), restoring sharp ventricles.

### Slide 8 — RESULT 2b (Gate 6a): Why Linear Shimming Isn't Enough (1:30)
- **Visual**: Animated ROI bar chart (`Core <10 Hz`, `Brain deep`, `Peri-cavity`) + `chi_f0` field map showing the quadratic dome.
- **Talking point**: Linear plane shimming (`chi_shimmed`) only nudges brain `std` from `47.8` to `46.2 Hz` (global `52.4% -> 49.3%`) and leaves `peri_cav` at `87.5%`. Why? The slice-90 air-head field is a **2nd-order quadratic bowl** (`+30..+45 Hz` center vs `-50..-250 Hz` cortical rim) plus a **dipolar sinus cavity**.

### Slide 9 — RESULT 3 (Gate 6b & 6c): Fat Density Scaling & Combined Interaction (2:00)
- **Visual**: `gate6bc_comparison.png` + 18 vs 39 fat-voxel scaling chart.
- **Talking point**: Doubling scalp fat voxels (`18 -> 39`, `--fat-preserve`) leaves per-voxel dropout unchanged (`82.6% -> 84.5%`) while scaling global L2 cleanly as $\sqrt{39/18} \approx 1.47\times$ (`9.32% -> 13.86%`). In combined `cs_chi_f0`, fat adds `8.55%` marginal global error on top of `chi_f0` with `19.2%` magnitude nonlinearity where scalp susceptibility shifts fat down to `-1,223 Hz`.

### Slide 10 — RESULT 4a (2 mm Study): High-Resolution 2 mm Reconstructions (1:15)
- **Visual**: `res2_compare_110.png` (6,943 spins, 78 fat voxels = 1.12% of head).
- **Talking point**: At 2 mm, anatomical sulci, ventricles, scalp fat ring, and peri-cavity ringing are clinically crisp. `cs_2mm` gives `8.35%` global L2 (220×220) / `6.25%` (110×110); `chi_f0_2mm` gives `32.1%` (110×110) with sharp `peri_cav = 43.3%` and `brain_deep = 22.6%`.

### Slide 11 — RESULT 4b (4 mm $\to$ 2 mm Convergence): Lattice vs True Physics (1:15)
- **Visual**: `res2_vs_res4_convergence.png` + convergence KPI comparison.
- **Talking point**: Explain the discrete spin-lattice effect cleanly: matching the analysis grid to phantom spacing (`55×55 -> 110×110`) shows smooth monotonic convergence (`chi_f0` global `36.3% -> 32.1%`, `brain_deep` `32.1% -> 22.6%`, ROI signal ratio `1.195 -> 1.042`).

### Slide 12 — RESULT 5 (Gate 8): Benchmark Against Shipped 1 mm Paper Data (2:00)
- **Visual**: `gate8_shipped_benchmark.png` (4-row comparison: shipped `slc30`, shipped `slc90`, ours 2 mm, ours 4 mm).
- **Talking point**: Our chemical-shift error (`8.4%` at 2 mm, `9.3–13.9%` at 4 mm) tightly brackets shipped `CS_slc90` (`11.3%`) with identical scalp-ring dropout (while shipped `slc30` hits `23.8%` due to orbital fat). For susceptibility, our `chi_f0` SSIM (`0.692–0.715`) matches shipped `Susc70Mhz_slc90` (`0.704`), and 2 mm `brain_deep` (`22.6%`) converges toward shipped `19.1%`.

### Slide 13 — Limitations, Dephasing Correction & Next Steps (1:00)
- **Visual**: Concise Assumptions & Roadmap cards (`R2 = R2*`, no intravoxel dephasing, 2D slice, higher-order shims & $B_0$-corrected recon).
- **Talking point**: Be transparent about assumptions: 1 spin/voxel omits sub-voxel intravoxel phase-cancellation dropout; next steps are analytical $|\nabla B_0|$ dephasing weighting, 2nd-order shimming, and $B_0$-corrected reconstruction (PowerGrid/BART).

### Slide 14 — Key Takeaways & Q&A (1:00)
- **Visual**: 4 concise physics takeaway cards + anticipated Q&A triggers.

---

## Anticipated Audience Q&A (With Exact Numbers)
1. **Why did your PSF become a ring before $Q = 1.3$?** — The textbook $Q \approx 1.3$ rule assumes a constant-angular-velocity Archimedean spiral; our `spiralout_gre.xml` is slew-rate-limited then gradient-amplitude-limited with BART inverse-NUFFT (`-l 0.05`), shifting ring onset into $Q \in (0.49, 0.99)$.
2. **Why did `chi_f0_2mm` have higher 220×220 L2 (67.7%) than 110×110 L2 (32.1%)?** — On the 1 mm (220×220) grid, 2 mm spins still form a 2-pixel checkerboard where 3/4 pixels are empty in `ref_2mm` and fill with blurred halos under off-resonance; 2×2 block averaging (`110×110`) removes the checkerboard and converges smoothly toward shipped 1 mm (`36.3% -> 32.1% -> 19.1%`).
3. **Why not just use JEMRIS's built-in $T_2'$?** — With 1 spin/voxel, `Sample.cpp:346` draws a single heavy-tailed Cauchy random kick per spin, causing 87.9% run-to-run variance; true Lorentzian $T_2'$ requires tens to hundreds of sub-voxel isochromats per voxel.
4. **Why does fat lose 2.2× extra signal at 1,043 Hz in Gate 7?** — The 2 kHz sinc RF excitation pulse (`Zeros = 2.5`) rolls off right at $\pm 1\text{ kHz}$, reducing fat flip angle on top of the 59.1 mm radial spiral blur.
