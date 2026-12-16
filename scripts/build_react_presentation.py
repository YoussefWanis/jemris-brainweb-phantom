#!/usr/bin/env python3
"""Generate an interactive, animated React.js 20-minute presentation with dual-screen Presenter View."""
import base64, json, pathlib

ROOT = pathlib.Path("/home/wanis/study_work")
OUT = ROOT / "report/presentation.html"

def b64(rel):
    return "data:image/png;base64," + base64.b64encode((ROOT / rel).read_bytes()).decode("ascii")

IMGS = {
    "gate2":   b64("logs/gate2_check/phantom_cs_chi.png"),
    "psf2d":   b64("study_v2/gate7_psf/gate7_psf_2d_montage.png"),
    "psfcrv":  b64("study_v2/gate7_psf/gate7_psf_curves.png"),
    "g6a":     b64("study_v2/gate6_res4/gate6a_chi_comparison.png"),
    "g6bc":    b64("study_v2/gate6_res4/gate6bc_comparison.png"),
    "res2cmp": b64("study_v2/res2_slc90/res2_compare_110.png"),
    "res2cvg": b64("study_v2/res2_slc90/res2_vs_res4_convergence.png"),
    "gate8":   b64("study_v2/gate8_shipped/gate8_shipped_benchmark.png"),
}

SLIDES = [
    {
        "id": 1, "tag": "TITLE", "timeMin": 0.5,
        "title": "Off-Resonance Physics in 7 T Spiral-Out GRE MRI",
        "subtitle": "Separating Chemical Shift, 3D Macroscopic Susceptibility, Shimming Order & Spiral PSF Ring Evolution",
        "kind": "hero",
        "kpis": [
            {"v": "7.0 T", "l": "Static Field B0", "s": "298.0 MHz (1 ppm = 298 Hz)"},
            {"v": "9.878 ms", "l": "Spiral Readout T_read", "s": "15 interleaves, 1 mm nominal"},
            {"v": "−1,043 Hz", "l": "3.5 ppm Fat Shift", "s": "Q = 10.3 cycles → 59.1 mm ring"},
            {"v": "Gates 0–8 + 2 mm", "l": "Verified Pipeline", "s": "JEMRIS 2.9.2 + BART NUFFT"},
        ],
        "notes": "Welcome! Today we present a physics-driven simulation study of 7 T spiral-out GRE MRI using JEMRIS and BART. We isolate how fat chemical shift and 3D air-tissue susceptibility degrade spiral images, quantify how much shimming rescues, and benchmark our 4 mm and 2 mm models directly against shipped 1 mm paper data. Press Right Arrow (→) to advance both screens."
    },
    {
        "id": 2, "tag": "PHYSICS MECHANISM", "timeMin": 1.75,
        "title": "Why Spiral-Out Off-Resonance Blurs Radially",
        "subtitle": "Interactive k-space trajectory & phase-accumulation simulator: drag Δf to watch Q = |Δf|·T_read evolve",
        "kind": "spiral_sim",
        "notes": "Unlike Cartesian MRI (where Δf causes a 1D spatial shift), in spiral-out MRI time t(k) grows radially outward from k=0. Thus off-resonance multiplies k-space by a radially varying phase exp(-i 2π Δf t(|k|)), convolving each spin with an isotropic blurring/ringing PSF governed by Q = |Δf|·T_read. Try dragging the Δf slider from 0 Hz to 132 Hz (Q=1.3) and 1,043 Hz (Q=10.3)!"
    },
    {
        "id": 3, "tag": "3D SUSCEPTIBILITY MODEL", "timeMin": 1.75,
        "title": "3D BrainWeb Anatomy & Fourier Dipole Physics",
        "subtitle": "ΔB/B0 = IFFT[(1/3 − kz²/k²) · FFT(χ)] verified on an analytical sphere to 0.32–2.80%",
        "kind": "dipole_sim",
        "img": "gate2",
        "notes": "We build our phantom from the 1.0 mm BrainWeb head, carve an ellipsoidal frontal-sinus air cavity at slice 90, and compute the 3D dipole field before slicing. On an analytical sphere (R=12 mm, Δχ=-9.4 ppm), interior shift is 0.000 Hz and exterior polar (+2/3) / equatorial (-1/3) fields match theory within 0.32–2.80%. Crucially, a non-spherical head produces BOTH a bulk f0 offset (-50.6 Hz) and curved higher-order gradients."
    },
    {
        "id": 4, "tag": "SIMULATION INTEGRITY", "timeMin": 1.5,
        "title": "Ensuring Pure Physics: Two JEMRIS Solver Catches",
        "subtitle": "Why every reported image difference is real Bloch/spiral physics — zero RNG or solver artifacts",
        "kind": "solver_fixes",
        "notes": "Before trusting any artifact metric, we verified unit/sign (Gate 3: slope/DB = -0.999997) and caught two critical JEMRIS 2.9.2 numerical defects: (1) per-spin clock()-seeded Cauchy R2' draws causing 87.9% run-to-run variance at 1 spin/voxel (fixed via deterministic R2 = R2* = 1/T2*, PR=0 → 0.0000% variance); (2) exact df=0.0 Hz cylindrical-coordinate singularity under-exciting GM/WM/fat/skin by -29% to -45% (fixed via 0.1 Hz floor → 0.00–0.01% Ernst accuracy)."
    },
    {
        "id": 5, "tag": "RESULT 1A · GATE 7 PSF", "timeMin": 1.5,
        "title": "Single-Spin Spiral PSF: 0 Hz → 1,043 Hz Evolution",
        "subtitle": "Interactive PSF Explorer — click any offset to inspect sub-pixel FWHM, peak collapse, and ring radius",
        "kind": "psf_explorer",
        "img": "psf2d",
        "notes": "Now to our core results! In Gate 7, we simulated a single deterministic 7 T GM spin at centre and +60 mm across 8 offsets. Click through 0 → 50 → 100 → 132 → 300 → 600 → 1043 Hz: peak signal collapses from 1.000 to 0.014, while the PSF expands from a 1.47 mm spot into a giant 59.14 mm bullseye ring at fat frequency (1,043 Hz, which also experiences 2.2× RF sinc bandwidth roll-off)."
    },
    {
        "id": 6, "tag": "RESULT 1B · GATE 7 PSF", "timeMin": 1.5,
        "title": "Earlier-Than-Q=1.3 Ring Onset & Near-Exact Shift Invariance",
        "subtitle": "FWHM grows linearly (~5.75·Q mm); disk-to-ring split occurs between Q = 0.49 and Q = 0.99",
        "kind": "figure_split",
        "img": "psfcrv",
        "bullets": [
            "Strict linear FWHM growth for Q ≥ 1: FWHM ≈ 5.75 · Q mm (5.82 mm at 100 Hz → 59.14 mm at 1,043 Hz).",
            "Disk-to-ring transition occurs EARLIER than Q = 1.3: single-peaked at 50 Hz (Q=0.49, I(0)/I_max=1.000), already hollow ring at 100 Hz (Q=0.99, I(0)/I_max=0.459, r_peak=1.30 mm).",
            "Non-monotonic central Fresnel/Bessel oscillation: I(0)/I_max goes 0.459 → 0.698 → 0.540 → 0.616 → 0.269.",
            "Centre vs +60 mm shift-invariance holds to 1.21–1.58% patch L2 through 600 Hz (|ΔFWHM| ≤ 0.03 mm), rising to 5.41% at 1,043 Hz near FOV edge."
        ],
        "notes": "Emphasize that we report what the physics actually shows without forcing textbook Q=1.3: because spiralout_gre.xml is slew-rate-limited then gradient-amplitude-limited with BART inverse-NUFFT, ring onset happens between 50 and 100 Hz (Q=0.49–0.99). Practical takeaway: 7 T spiral-out off-resonance tolerance must target |Δf| ≤ 50 Hz."
    },
    {
        "id": 7, "tag": "RESULT 2A · GATE 6A SHIMMING", "timeMin": 1.5,
        "title": "Susceptibility Decomposition: Bulk f0 Tuning Rescues the Brain Core",
        "subtitle": "Interactive shimming toggle — compare Uncentred, f0-Centred (−50.6 Hz), and Linear-Shimmed",
        "kind": "shim_explorer",
        "img": "g6a",
        "notes": "In Gate 6a we decomposed 7 T susceptibility into removable vs unshimmable components. Uncentred chi had 68.4% global L2 and 55.6% central brain-core error because the elliptical head has a -50.6 Hz bulk shift. Removing just the brain median (chi_f0) slashes central brain-core (<10 Hz) error 4× at 220×220 (55.6% → 14.1%) and 8× at 55×55 (45.8% → 5.6%), restoring razor-sharp ventricles!"
    },
    {
        "id": 8, "tag": "RESULT 2B · GATE 6A SHIMMING", "timeMin": 1.5,
        "title": "Why 1st-Order Linear Shimming Isn't Enough at 7 T",
        "subtitle": "The slice-90 field is a 2nd-order quadratic dome (+30..+45 Hz center vs −50..−250 Hz rim) + sinus dipole",
        "kind": "figure_split",
        "img": "g6a",
        "bullets": [
            "Linear plane shimming (chi_shimmed) barely lowers brain Δf std: 47.8 Hz → 46.2 Hz (global L2: 52.4% → 49.3%, SSIM: 0.692 → 0.715).",
            "Full brain_deep (>28 mm from cavity) stays at 38.6–43.2% because the head-air boundary creates a 2nd-order quadratic bowl around the cortical rim.",
            "Localized frontal-sinus dipole (−428..+729 Hz) keeps peri-cavity error severe across all shims: 93.2% (uncentred) → 85.1% (f0) → 87.5% (linear).",
            "Physical conclusion: 7 T spiral-out requires ≥2nd-order spherical-harmonic shimming or model-based B0-corrected reconstruction."
        ],
        "notes": "This directly answers why deep-brain error didn't drop to zero after f0-centring: look at the top row of the field map — the center is pale orange (+30 to +45 Hz) while the entire cortical rim is blue (-50 to -250 Hz). That curvature is 2nd-order (x²+y²), invisible to 0th- and 1st-order shims."
    },
    {
        "id": 9, "tag": "RESULT 3 · GATE 6B & 6C", "timeMin": 2.0,
        "title": "Chemical-Shift Density Scaling (√N) & Combined Interaction",
        "subtitle": "18-voxel (nn, 1.03%) vs 39-voxel (--fat-preserve, 2.23%) scalp fat ring & f0-centred cs_chi_f0",
        "kind": "figure_split",
        "img": "g6bc",
        "bullets": [
            "Doubling scalp fat voxels (18 → 39) scales global rel L2 by 1.49× (9.32% → 13.86% at 220×220; 6.52% → 9.79% at 55×55) — exact incoherent √(39/18) = 1.47× scaling!",
            "Per-voxel fat signal dropout is invariant (~83–85% L2, mean intensity 0.33 of ref) as each fat spin smears into a 59 mm ring.",
            "Near-fat error rises 32.9% → 37.7% over a 30% larger scalp band (317 → 412 vox); far-interior sidelobes remain small (2.02% → 2.77%).",
            "Combined cs_chi_f0: marginal fat impact ||cs_chi_f0 − chi_f0|| / ||ref|| = 8.55% (vs 9.32% alone); magnitude nonlinearity = 19.2% where scalp χ pushes fat to −1,223 Hz."
        ],
        "notes": "Notice how cleanly physics scales: doubling the fat ring doubles the smeared ring power, so L2 amplitude grows as √2 ≈ 1.47×. Also emphasize the caveat: 'chemical shift is tightly localized' holds for slice 90's thin 1–2% scalp ring, whereas slices with abundant orbital fat (like shipped slc30) see much larger global impact."
    },
    {
        "id": 10, "tag": "RESULT 4A · 2 MM STUDY", "timeMin": 1.25,
        "title": "High-Resolution 2 mm Reconstructions (6,943 Spins, 78 Fat)",
        "subtitle": "Natural 1.12% scalp fat ring (matching 1 mm's 1.15%), f0 = −46.33 Hz, clinical-grade sulcal detail",
        "kind": "figure_split",
        "img": "res2cmp",
        "bullets": [
            "All 4 cases simulated serially (~47–51 min each): ref_2mm, cs_2mm, chi_f0_2mm, cs_chi_f0_2mm.",
            "cs_2mm (78 fat voxels): global L2 = 8.35% (220×220) / 6.25% (110×110 blk), fat ROI = 67.0% / 57.0%, far-interior = 2.12% / 1.31%, SSIM = 0.967.",
            "chi_f0_2mm (110×110 blk): global L2 = 32.08%, peri-cavity = 43.28%, brain_deep = 22.56%, SSIM = 0.643.",
            "cs_chi_f0_2mm: marginal fat effect = 8.65% (matching cs_2mm's 8.35%); magnitude nonlinearity = 15.1% (220) / 19.5% (110)."
        ],
        "notes": "Look at how crisp the 2 mm anatomy is! The ventricles, sulci, cortical ribbon, continuous scalp fat ring, and localized anterior sinus ringing look like real 7 T spiral MRI."
    },
    {
        "id": 11, "tag": "RESULT 4B · CONVERGENCE", "timeMin": 1.25,
        "title": "4 mm → 2 mm Resolution Convergence & Spin-Lattice Physics",
        "subtitle": "Phantom-matched block-averaged errors converge monotonically toward the continuous 1 mm limit",
        "kind": "figure_split",
        "img": "res2cvg",
        "bullets": [
            "Chemical shift is already converged at 4 mm: global L2 6.52% (4 mm blk) → 6.25% (2 mm blk); 220×220 9.32% → 8.35%.",
            "Susceptibility (chi_f0) converges monotonically on matched grids: global 36.32% → 32.08%, brain_deep 32.12% → 22.56%, peri-cav 47.12% → 43.28%.",
            "ROI signal conservation converges toward exact 1.000: 1.195 (4 mm blk) → 1.042 (2 mm blk) → 0.998 (shipped 1 mm).",
            "Key numerical insight: on raw 220×220 grids, any discrete spin spacing > 1 mm creates empty inter-spin pixels that fill under blurring; matching the evaluation grid to phantom spacing isolates true physical convergence."
        ],
        "notes": "This slide shows why running 2 mm was so valuable: it proves our 4 mm physics conclusions hold at 4× higher spin density, while explaining the exact discrete-lattice reason why raw 220×220 L2 differs from phantom-matched block averages."
    },
    {
        "id": 12, "tag": "RESULT 5 · GATE 8 BENCHMARK", "timeMin": 2.0,
        "title": "Benchmark Against Shipped 1 mm Paper Data (slc30 & slc90)",
        "subtitle": "Direct quantitative & morphological validation against mrphysics-bonn/python-ismrmrd-reco",
        "kind": "figure_split",
        "img": "gate8",
        "bullets": [
            "Chemical shift (slc90): shipped CS_slc90 (11.31% L2, l2_ratio=0.993) is tightly bracketed by our 2 mm cs_2mm (8.35%), 4 mm cs18 (9.32%), and 4 mm cs39 (13.86%) with identical scalp fat-ring dropout.",
            "Fat-abundance validation: shipped CS_slc30 jumps to 23.81% (SSIM 0.769) due to abundant retro-orbital fat — confirming our Gate 6b fat-density scaling.",
            "Susceptibility (slc90): shipped Susc70Mhz_slc90 (SSIM 0.704, RMSE_roi 0.090) matches our chi_f0 / chi_shimmed SSIM (0.692–0.715) and RMSE_roi (0.084–0.091).",
            "Our 2 mm brain_deep L2 (22.6%) converges closely toward shipped 1 mm Susc70Mhz_slc90 (19.1%), with remaining difference from our carved slc90 cavity and unshimmed 7 T quadratic dome."
        ],
        "notes": "Gate 8 is our external reality check against the published Bonn reconstruction repo's shipped simulations. Both chemical shift morphology/amplitude and susceptibility SSIM/deep-brain degradation align remarkably closely across 4 mm → 2 mm → shipped 1 mm."
    },
    {
        "id": 13, "tag": "LIMITATIONS & ROADMAP", "timeMin": 1.0,
        "title": "Model Assumptions, Dephasing Correction & Next Steps",
        "subtitle": "Transparent boundaries of the current 2D deterministic model and the path forward",
        "kind": "roadmap",
        "notes": "Be upfront about our assumptions: deterministic R2 = R2* = 1/T2* with 1 spin/voxel omits sub-voxel intravoxel phase-cancellation dropout across steep sinus gradients, and readout is 2D without through-plane z-gradient dephasing. Our updated proposal lays out three concrete next steps: analytical |∇B0| intravoxel dephasing attenuation, 2nd-order spherical-harmonic shimming, and model-based B0-corrected spiral reconstruction."
    },
    {
        "id": 14, "tag": "SYNTHESIS & Q&A", "timeMin": 1.0,
        "title": "Key Physics Takeaways & Discussion",
        "subtitle": "Four verified takeaways for 7 T spiral-out GRE protocol design",
        "kind": "takeaways",
        "notes": "Wrap up with the four crisp takeaways: (1) Spiral PSF becomes ring-like before Q=1.3 (50–100 Hz) and widens at ~5.75 mm/cycle → keep |Δf| ≤ 50 Hz; (2) f0-centring rescues central brain core 4–8×, but 2nd-order dome + sinus dipole require higher-order shims/B0 recon; (3) Fat chemical shift scales as √N_fat and requires FatSat at 7 T; (4) Solver verification caught two real JEMRIS bugs, yielding 4 mm → 2 mm → 1 mm validated convergence. Thank you — happy to take questions!"
    },
]

HTML = rf"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>7 T Spiral-Out MRI Off-Resonance Physics — Interactive Presentation</title>
<script crossorigin src="https://cdn.jsdelivr.net/npm/react@18/umd/react.production.min.js"></script>
<script crossorigin src="https://cdn.jsdelivr.net/npm/react-dom@18/umd/react-dom.production.min.js"></script>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<style>
  :root {{
    --bg: #080c12;
    --panel: #111824;
    --panel2: #162030;
    --border: #253449;
    --text: #edf2f7;
    --muted: #94a9c2;
    --blue: #58a6ff;
    --purple: #a78bfa;
    --orange: #f59e0b;
    --green: #34d399;
    --red: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  html, body, #root {{ margin:0; padding:0; width:100%; height:100%; overflow:hidden; background:var(--bg); color:var(--text); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }}
  @keyframes fadeSlideIn {{
    from {{ opacity:0; transform:translateY(18px) scale(0.99); }}
    to {{ opacity:1; transform:translateY(0) scale(1); }}
  }}
  @keyframes popIn {{
    from {{ opacity:0; transform:translateY(12px); }}
    to {{ opacity:1; transform:translateY(0); }}
  }}
  .slide-stage {{
    width:100%; height:100%; display:flex; flex-direction:column;
    background: radial-gradient(circle at 82% 14%, rgba(88,166,255,0.12), transparent 36%),
                radial-gradient(circle at 12% 88%, rgba(167,139,250,0.10), transparent 38%),
                var(--bg);
  }}
  .topbar {{
    height:46px; padding:0 22px; display:flex; align-items:center; justify-content:space-between;
    border-bottom:1px solid var(--border); background:rgba(12,18,28,0.85); backdrop-filter:blur(8px);
    font-size:0.84rem; color:var(--muted); flex-shrink:0;
  }}
  .topbar .left {{ display:flex; align-items:center; gap:12px; }}
  .tag-pill {{
    padding:3px 10px; border-radius:999px; font-weight:700; font-size:0.74rem; letter-spacing:0.06em;
    background:rgba(88,166,255,0.14); color:#93c5fd; border:1px solid rgba(88,166,255,0.35);
  }}
  .btn {{
    background:var(--panel2); color:var(--text); border:1px solid var(--border); border-radius:7px;
    padding:5px 11px; font-size:0.8rem; cursor:pointer; font-weight:600; transition:all 0.15s ease;
    text-decoration:none; display:inline-flex; align-items:center; gap:5px;
  }}
  .btn:hover {{ background:#1f2f45; border-color:var(--blue); }}
  .btn.primary {{ background:linear-gradient(90deg,#2563eb,#7c3aed); border-color:#60a5fa; color:#fff; }}
  .content {{
    flex:1; padding:24px 38px 18px; overflow-y:auto; display:flex; flex-direction:column;
    animation: fadeSlideIn 0.35s cubic-bezier(0.22, 1, 0.36, 1);
  }}
  .slide-title {{ margin:0 0 4px; font-size:clamp(1.45rem, 2.5vw, 2.2rem); letter-spacing:-0.02em; color:#fff; }}
  .slide-sub {{ margin:0 0 18px; font-size:clamp(0.92rem, 1.25vw, 1.08rem); color:var(--muted); }}
  .grid-2 {{ display:grid; grid-template-columns: 1.15fr 0.85fr; gap:22px; flex:1; min-height:0; align-items:center; }}
  .grid-2.eq {{ grid-template-columns: 1fr 1fr; }}
  .card {{
    background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:16px 18px;
    animation: popIn 0.4s ease both;
  }}
  .kpi-row {{ display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; margin-top:22px; }}
  .kpi-box {{
    background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:18px;
    animation: popIn 0.45s ease both;
  }}
  .kpi-box .v {{ font-size:1.75rem; font-weight:800; color:var(--blue); margin:4px 0; }}
  .kpi-box .l {{ font-size:0.78rem; text-transform:uppercase; letter-spacing:0.06em; color:var(--muted); font-weight:700; }}
  .kpi-box .s {{ font-size:0.84rem; color:#cbd5e1; }}
  .fig-box {{
    background:#05080d; border:1px solid var(--border); border-radius:12px; padding:10px;
    display:flex; align-items:center; justify-content:center; max-height:66vh; overflow:hidden;
  }}
  .fig-box img {{ max-width:100%; max-height:63vh; object-fit:contain; border-radius:6px; }}
  ul.phys-list {{ margin:0; padding-left:20px; display:flex; flex-direction:column; gap:11px; font-size:0.98rem; line-height:1.5; }}
  ul.phys-list li {{ animation: popIn 0.4s ease both; }}
  .bar-row {{ margin:10px 0; }}
  .bar-lbl {{ display:flex; justify-content:space-between; font-size:0.86rem; margin-bottom:4px; }}
  .bar-track {{ height:12px; background:#0b111a; border-radius:999px; overflow:hidden; border:1px solid var(--border); }}
  .bar-fill {{ height:100%; border-radius:999px; transition:width 0.5s cubic-bezier(0.22,1,0.36,1); }}
  .footer {{
    height:44px; padding:0 22px; display:flex; align-items:center; justify-content:space-between;
    border-top:1px solid var(--border); background:rgba(12,18,28,0.9); flex-shrink:0; font-size:0.82rem; color:var(--muted);
  }}
  .prog-wrap {{ position:fixed; bottom:44px; left:0; right:0; height:3px; background:#142030; }}
  .prog-bar {{ height:100%; background:linear-gradient(90deg,var(--blue),var(--purple)); transition:width 0.3s ease; }}
  .notes-drawer {{
    position:fixed; bottom:52px; left:22px; right:22px; max-height:26vh; overflow-y:auto;
    background:rgba(15,23,36,0.96); border:1px solid var(--blue); border-radius:10px; padding:14px 18px;
    box-shadow:0 12px 36px rgba(0,0,0,0.6); z-index:40; font-size:0.92rem; line-height:1.55;
  }}
  .overview-modal {{
    position:fixed; inset:0; background:rgba(6,10,16,0.94); z-index:50; padding:28px; overflow-y:auto;
  }}
  .overview-grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(230px, 1fr)); gap:14px; margin-top:16px; }}
  .ov-card {{
    background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:12px; cursor:pointer;
    transition:all 0.15s ease;
  }}
  .ov-card:hover, .ov-card.active {{ border-color:var(--blue); background:#182436; }}
  /* Presenter View */
  .pres-root {{
    width:100%; height:100%; display:grid; grid-template-rows:52px 1fr 110px; background:#070b11;
  }}
  .pres-main {{
    display:grid; grid-template-columns: 1.2fr 0.8fr; gap:16px; padding:16px; min-height:0;
  }}
  .pres-col {{ display:flex; flex-direction:column; gap:14px; min-height:0; }}
  .pres-box {{
    background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:14px 16px; overflow-y:auto;
  }}
  table.mini {{ width:100%; border-collapse:collapse; font-size:0.84rem; }}
  table.mini th, table.mini td {{ border:1px solid var(--border); padding:6px 8px; text-align:right; }}
  table.mini th {{ background:#1a2535; color:#cfe3ff; }}
  table.mini td:first-child, table.mini th:first-child {{ text-align:left; }}
  .eq-box {{
    background:#0a1019; padding:10px 14px; border-left:3px solid var(--blue); border-radius:0 8px 8px 0;
    margin:10px 0; overflow-x:auto; color:#f1f5f9;
  }}
  .katex {{ font-size: 1.05em; }}
  .katex-display {{ margin: 0.35em 0 !important; }}
  @media (max-width: 900px) {{
    .grid-2, .grid-2.eq, .kpi-row, .pres-main {{ grid-template-columns:1fr; }}
    .content {{ padding:14px 16px; }}
  }}
</style>
</head>
<body>
<div id="root"></div>
<script>
const {{ useState, useEffect, useRef }} = React;
const e = React.createElement;

function Tex({{ tex, display=false, style={{}} }}) {{
  const html = (window.katex && window.katex.renderToString)
    ? window.katex.renderToString(tex, {{ displayMode: display, throwOnError: false }})
    : tex;
  return e(display ? "div" : "span", {{
    className: display ? "eq-box" : "",
    style,
    dangerouslySetInnerHTML: {{ __html: html }}
  }});
}}

const IMGS = {json.dumps(IMGS)};
const SLIDES = {json.dumps(SLIDES)};
const PSF_DATA = [
  {{ df: 0,    Q: 0.00, fwhm: 1.47, pk: 1.000, rpk: 0.00, c2p: 1.000, morph: "Single-peaked", si: "1.21%" }},
  {{ df: 50,   Q: 0.49, fwhm: 1.61, pk: 0.692, rpk: 0.00, c2p: 1.000, morph: "Single-peaked", si: "1.24%" }},
  {{ df: 100,  Q: 0.99, fwhm: 5.82, pk: 0.257, rpk: 1.30, c2p: 0.459, morph: "Ring-like (ONSET!)", si: "1.26%" }},
  {{ df: 132,  Q: 1.30, fwhm: 7.69, pk: 0.201, rpk: 2.30, c2p: 0.698, morph: "Ring-like", si: "1.24%" }},
  {{ df: 200,  Q: 1.98, fwhm: 11.49, pk: 0.137, rpk: 4.25, c2p: 0.540, morph: "Ring-like", si: "1.29%" }},
  {{ df: 300,  Q: 2.96, fwhm: 16.70, pk: 0.101, rpk: 6.30, c2p: 0.557, morph: "Ring-like", si: "1.33%" }},
  {{ df: 600,  Q: 5.93, fwhm: 33.79, pk: 0.046, rpk: 13.40, c2p: 0.616, morph: "Ring-like", si: "1.58%" }},
  {{ df: 1043, Q: 10.30, fwhm: 59.14, pk: 0.014, rpk: 25.25, c2p: 0.269, morph: "Giant 59 mm Ring + RF roll-off", si: "5.41%" }},
];
const SHIM_DATA = {{
  uncentred: {{ label: "chi_uncentred (no shim)", med: "−50.6 Hz", std: "47.8 Hz", glob: 68.4, deep: 62.8, core220: 55.6, core55: 45.8, cav: 93.2, ssim: "0.560" }},
  f0:        {{ label: "chi_f0 (median removed)", med: "+0.1 Hz",  std: "47.8 Hz", glob: 52.4, deep: 43.2, core220: 14.1, core55: 5.6,  cav: 85.1, ssim: "0.692" }},
  linear:    {{ label: "chi_shimmed (linear plane)", med: "+7.0 Hz", std: "46.2 Hz", glob: 49.3, deep: 38.6, core220: 18.9, core55: 13.0, cav: 87.5, ssim: "0.715" }},
}};

function SpiralCanvas({{ df }}) {{
  const ref = useRef(null);
  useEffect(() => {{
    const cv = ref.current; if (!cv) return;
    const ctx = cv.getContext("2d");
    let anim = 0, raf;
    const draw = () => {{
      anim = (anim + 0.008) % 1;
      const W = cv.width, H = cv.height, cx = W * 0.34, cy = H * 0.5, R = Math.min(W * 0.28, H * 0.42);
      ctx.clearRect(0, 0, W, H);
      // Axes
      ctx.strokeStyle = "#1f2e42"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(cx - R - 10, cy); ctx.lineTo(cx + R + 10, cy); ctx.moveTo(cx, cy - R - 10); ctx.lineTo(cx, cy + R + 10); ctx.stroke();
      // 15 background interleaves
      for (let il = 0; il < 15; il++) {{
        const a0 = (il / 15) * Math.PI * 2;
        ctx.beginPath();
        ctx.strokeStyle = il === 0 ? "rgba(88,166,255,0.9)" : "rgba(88,166,255,0.16)";
        ctx.lineWidth = il === 0 ? 2.2 : 1;
        for (let i = 0; i <= 140; i++) {{
          const u = i / 140;
          const th = a0 + u * 6.5 * Math.PI;
          const r = u * R;
          const x = cx + r * Math.cos(th), y = cy + r * Math.sin(th);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }}
        ctx.stroke();
      }}
      // Moving readout point on interleaf 0
      const u = anim;
      const th = u * 6.5 * Math.PI;
      const px = cx + u * R * Math.cos(th), py = cy + u * R * Math.sin(th);
      ctx.fillStyle = "#f59e0b";
      ctx.beginPath(); ctx.arc(px, py, 6, 0, Math.PI * 2); ctx.fill();

      // Right side: Rotating phase error phasor + predicted PSF ring
      const rx = W * 0.77, ry = H * 0.5, PR = Math.min(W * 0.16, H * 0.34);
      const Q = df * 0.009878;
      const phi = -2 * Math.PI * Q * u;
      // Predicted blur ring glow
      const blurR = Math.min(PR * 0.95, 6 + Q * 7.5);
      const grad = ctx.createRadialGradient(rx, ry, Math.max(1, blurR * 0.45), rx, ry, blurR + 8);
      grad.addColorStop(0, Q >= 0.8 ? "rgba(245,158,11,0.08)" : "rgba(245,158,11,0.55)");
      grad.addColorStop(0.7, "rgba(245,158,11,0.55)");
      grad.addColorStop(1, "rgba(245,158,11,0)");
      ctx.fillStyle = grad;
      ctx.beginPath(); ctx.arc(rx, ry, blurR + 8, 0, Math.PI * 2); ctx.fill();
      // Phasor circle
      ctx.strokeStyle = "#334863"; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(rx, ry, PR, 0, Math.PI * 2); ctx.stroke();
      // Phasor arrow
      ctx.strokeStyle = "#34d399"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx + PR * Math.cos(phi), ry + PR * Math.sin(phi)); ctx.stroke();
      ctx.fillStyle = "#e2e8f0"; ctx.font = "600 12px sans-serif";
      ctx.fillText("k-space (15 spiral-out interleaves)", 18, 22);
      ctx.fillText("Phase error φ(t) & PSF ring", W * 0.59, 22);
      ctx.fillStyle = "#93c5fd"; ctx.font = "700 13px monospace";
      ctx.fillText(`t = ${{(u*9.878).toFixed(2)}} ms  |  Q = ${{Q.toFixed(2)}} cyc  |  φ(t) = ${{(phi*180/Math.PI).toFixed(0)}}°`, 18, H - 14);
      raf = requestAnimationFrame(draw);
    }};
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }}, [df]);
  return e("canvas", {{ ref, width: 620, height: 300, style: {{ width:"100%", height:"auto", background:"#070c14", borderRadius:10, border:"1px solid #253449" }} }});
}}

function DipoleCanvas() {{
  const ref = useRef(null);
  useEffect(() => {{
    const cv = ref.current; if (!cv) return;
    const ctx = cv.getContext("2d");
    let t = 0, raf;
    const draw = () => {{
      t += 0.025;
      const W = cv.width, H = cv.height, cx = W / 2, cy = H / 2;
      ctx.clearRect(0, 0, W, H);
      // B0 arrow
      ctx.strokeStyle = "#58a6ff"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(34, H - 24); ctx.lineTo(34, 24); ctx.stroke();
      ctx.fillStyle = "#93c5fd"; ctx.font = "700 12px sans-serif"; ctx.fillText("B0 (z)", 14, 18);
      // Polar (+) and Equatorial (-) dipole lobes: (3 cos^2(theta) - 1)
      const pulse = 1 + 0.04 * Math.sin(t);
      for (let ang = 0; ang < Math.PI * 2; ang += 0.04) {{
        const val = 3 * Math.cos(ang) * Math.cos(ang) - 1;
        const r = Math.abs(val) * 44 * pulse + 22;
        const x = cx + r * Math.sin(ang), y = cy - r * Math.cos(ang);
        ctx.fillStyle = val >= 0 ? "rgba(248,113,113,0.45)" : "rgba(88,166,255,0.45)";
        ctx.beginPath(); ctx.arc(x, y, 4.5, 0, Math.PI * 2); ctx.fill();
      }}
      // Air cavity sphere
      ctx.fillStyle = "#0b111a"; ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(cx, cy, 22, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#fff"; ctx.font = "700 11px sans-serif"; ctx.textAlign = "center";
      ctx.fillText("AIR", cx, cy + 4);
      ctx.fillStyle = "#fca5a5"; ctx.fillText("Polar: +(2/3)Δχ(R/r)³", cx, 22);
      ctx.fillStyle = "#93c5fd"; ctx.fillText("Equatorial (axial slice): −(1/3)Δχ(R/r)³", cx, H - 12);
      ctx.textAlign = "left";
      raf = requestAnimationFrame(draw);
    }};
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }}, []);
  return e("canvas", {{ ref, width: 420, height: 260, style: {{ width:"100%", height:"auto", background:"#070c14", borderRadius:10, border:"1px solid #253449" }} }});
}}

function Bar({{ label, val, max=100, color="#58a6ff", suffix="%" }}) {{
  const pct = Math.min(100, (val / max) * 100);
  return e("div", {{ className: "bar-row" }},
    e("div", {{ className: "bar-lbl" }}, e("span", null, label), e("strong", {{ style: {{ color }} }}, `${{val.toFixed(1)}}${{suffix}}`)),
    e("div", {{ className: "bar-track" }}, e("div", {{ className: "bar-fill", style: {{ width: `${{pct}}%`, background: color }} }}))
  );
}}

function SlideBody({{ slide }}) {{
  const [simDf, setSimDf] = useState(132);
  const [psfIdx, setPsfIdx] = useState(2); // default 100 Hz (ring onset!)
  const [shimKey, setShimKey] = useState("f0");

  if (slide.kind === "hero") {{
    return e("div", {{ style: {{ flex:1, display:"flex", flexDirection:"column", justifyContent:"center" }} }},
      e("div", {{ style: {{ maxWidth:920 }} }},
        e("h1", {{ style: {{ fontSize:"clamp(2.1rem, 4vw, 3.2rem)", margin:"0 0 12px", lineHeight:1.12, background:"linear-gradient(90deg,#ffffff,#93c5fd,#c4b5fd)", WebkitBackgroundClip:"text", WebkitTextFillColor:"transparent" }} }}, slide.title),
        e("p", {{ style: {{ fontSize:"1.2rem", color:"var(--muted)", margin:"0 0 20px" }} }}, slide.subtitle),
        e("div", {{ style: {{ display:"flex", gap:10, flexWrap:"wrap" }} }},
          e("span", {{ className:"tag-pill" }}, "Press → or Space to Advance"),
          e("span", {{ className:"tag-pill", style:{{ borderColor:"#34d399", color:"#6ee7b7", background:"rgba(52,211,153,0.12)" }} }}, "Press P for Dual-Screen Presenter View")
        )
      ),
      e("div", {{ className:"kpi-row" }}, slide.kpis.map((k, i) =>
        e("div", {{ key:i, className:"kpi-box", style:{{ animationDelay: `${{i*0.08}}s` }} }},
          e("div", {{ className:"l" }}, k.l), e("div", {{ className:"v" }}, k.v), e("div", {{ className:"s" }}, k.s)
        )
      ))
    );
  }}

  if (slide.kind === "spiral_sim") {{
    const Q = simDf * 0.009878;
    const estFwhm = Q < 0.5 ? (1.47 + 0.28 * Q) : (5.75 * Q);
    return e("div", {{ className:"grid-2" }},
      e("div", {{ className:"card" }},
        e(SpiralCanvas, {{ df: simDf }}),
        e("div", {{ style:{{ marginTop:14 }} }},
          e("div", {{ style:{{ display:"flex", justifyContent:"space-between", fontSize:"0.9rem", marginBottom:6 }} }},
            e("span", null, "Interactive Off-Resonance Δf:"),
            e("strong", {{ style:{{ color:"#f59e0b" }} }}, `${{simDf}} Hz  (Q = ${{Q.toFixed(2)}} cycles)`)
          ),
          e("input", {{ type:"range", min:0, max:1043, step:1, value:simDf, onChange: ev => setSimDf(Number(ev.target.value)), style:{{ width:"100%" }} }}),
          e("div", {{ style:{{ display:"flex", gap:8, marginTop:8, flexWrap:"wrap" }} }},
            [0, 50, 100, 132, 300, 1043].map(v => e("button", {{ key:v, className:"btn", onClick:() => setSimDf(v) }}, `${{v}} Hz`))
          )
        )
      ),
      e("div", {{ className:"card" }},
        e("h3", {{ style:{{ marginTop:0, color:"#93c5fd" }} }}, "Radial Phase Accumulation"),
        e(Tex, {{ display:true, tex: String.raw`S\!\left(\mathbf{{k}}(t)\right) = \iint \rho(\mathbf{{r}})\, e^{{-i 2\pi \mathbf{{k}}(t)\cdot\mathbf{{r}}}}\, e^{{-i 2\pi \Delta f(\mathbf{{r}})(T_E + t)}}\, e^{{-(T_E + t)/T_2^*(\mathbf{{r}})}}\, d\mathbf{{r}}` }}),
        e(Tex, {{ display:true, tex: String.raw`Q = |\Delta f|\, T_{{\text{{read}}}}, \qquad T_{{\text{{read}}}} = 9.878\ \text{{ms}}` }}),
        e("ul", {{ className:"phys-list", style:{{ marginTop:12 }} }},
          e("li", null, e("strong", null, "Cartesian vs Spiral: "), "Cartesian shifts along readout; spiral-out maps ", e(Tex, {{ tex: String.raw`\Delta f` }}), " into isotropic radial blurring & concentric rings."),
          e("li", null, e("strong", null, "Live prediction: "), "At ", e(Tex, {{ tex: String.raw`\Delta f = ${{simDf}}\ \text{{Hz}}` }}), " (", e(Tex, {{ tex: String.raw`Q = ${{Q.toFixed(2)}}` }}), "), predicted ", e(Tex, {{ tex: String.raw`\text{{FWHM}} \approx ${{estFwhm.toFixed(1)}}\ \text{{mm}}` }}), ` (${{Q >= 0.85 ? "ring-like" : "single-peaked"}}).`)
        )
      )
    );
  }}

  if (slide.kind === "dipole_sim") {{
    return e("div", {{ className:"grid-2 eq" }},
      e("div", {{ className:"card" }},
        e(DipoleCanvas),
        e(Tex, {{ display:true, tex: String.raw`\Delta f_\chi(\mathbf{{r}}) = \gamma B_0\, \mathcal{{F}}^{{-1}}\!\left[\left(\tfrac{{1}}{{3}} - \frac{{k_z^2}}{{k^2}}\right)\mathcal{{F}}(\chi)\right]` }}),
        e("ul", {{ className:"phys-list", style:{{ marginTop:8, fontSize:"0.9rem" }} }},
          e("li", null, "Sphere check (", e(Tex, {{ tex: String.raw`R=12\ \text{{mm}},\ \Delta\chi=-9.4\ \text{{ppm}}` }}), "): interior ", e(Tex, {{ tex: String.raw`0.000\ \text{{Hz}}` }}), ", exterior ", e(Tex, {{ tex: String.raw`\pm(2/3,\,-1/3)\Delta\chi(R/r)^3` }}), " verified to 0.32–2.80%."),
          e("li", null, "Non-spherical head creates ", e(Tex, {{ tex: String.raw`f_0 = -50.6\ \text{{Hz}}` }}), " bulk shift + 2nd-order quadratic dome + localized sinus dipole.")
        )
      ),
      e("div", {{ className:"fig-box" }}, e("img", {{ src: IMGS[slide.img], alt:"Phantom & field map" }}))
    );
  }}

  if (slide.kind === "solver_fixes") {{
    return e("div", {{ className:"grid-2 eq" }},
      e("div", {{ className:"card" }},
        e("h3", {{ style:{{ marginTop:0, color:"#f59e0b" }} }}, "Catch #1: Stochastic Cauchy ", e(Tex, {{ tex: String.raw`R_2'` }}), " RNG"),
        e(Tex, {{ display:true, tex: String.raw`\Delta\omega_{{\text{{rand}}}} = \tan\!\bigl(\pi(u - \tfrac{{1}}{{2}})\bigr)\,(R_2^* - R_2)` }}),
        e("p", {{ style:{{ fontSize:"0.86rem", color:"var(--muted)", margin:"4px 0 8px" }} }}, "Sample.cpp:332-346 + Sample.h:424 (clock()-seeded Cauchy kick + 1% jitter at 1 spin/voxel):"),
        e(Bar, {{ label:"Default (R2 ≠ R2*, PR = 1%)", val:87.9, color:"#f87171" }}),
        e(Bar, {{ label:"PR = 0 only (Cauchy R2' still active)", val:62.0, color:"#f59e0b" }}),
        e(Bar, {{ label:"Deterministic GRE (R2 = R2* = 1/T2*, PR = 0)", val:0.0, color:"#34d399" }}),
        e("p", {{ style:{{ fontSize:"0.86rem", color:"#6ee7b7", marginTop:8 }} }}, "Full-brain far-from-fat cs−ref dropped from 33.94% → 2.02%.")
      ),
      e("div", {{ className:"card" }},
        e("h3", {{ style:{{ marginTop:0, color:"#f59e0b" }} }}, "Catch #2: Exact ", e(Tex, {{ tex: String.raw`\Delta f = 0.0\ \text{{Hz}}` }}), " Singularity"),
        e(Tex, {{ display:true, tex: String.raw`\dot{{\phi}} = \frac{{\cos\phi\,\dot{{M}}_y - \sin\phi\,\dot{{M}}_x}}{{\max(M_{{xy}},\,\text{{ATOL1}})}}` }}),
        e("p", {{ style:{{ fontSize:"0.85rem", color:"var(--muted)", margin:"4px 0 6px" }} }}, "Bloch_CV_Model.cpp:159: ", e(Tex, {{ tex: String.raw`0.1\ \text{{Hz}}` }}), " floor (", e(Tex, {{ tex: String.raw`Q=0.001` }}), ") restores exact Ernst signal:"),
        e("table", {{ className:"mini", style:{{ marginTop:6 }} }},
          e("thead", null, e("tr", null, e("th", null, "Tissue"), e("th", null, "Ernst"), e("th", null, "df=0.0 Hz"), e("th", null, "df=0.1 Hz"))),
          e("tbody", null,
            [["GM","0.1212","−29.3%"," +0.01%"],["WM","0.1025","−37.5%"," +0.00%"],["Fat","0.1216","−33.5%"," −0.00%"],["Skin","0.0932","−44.8%"," +0.01%"],["CSF","0.1608","−7.8%"," +0.49%"]].map((r,i) =>
              e("tr", {{ key:i }}, e("td", null, r[0]), e("td", null, r[1]), e("td", {{ style:{{ color:"#f87171" }} }}, r[2]), e("td", {{ style:{{ color:"#34d399", fontWeight:700 }} }}, r[3]))
            )
          )
        )
      )
    );
  }}

  if (slide.kind === "psf_explorer") {{
    const p = PSF_DATA[psfIdx];
    return e("div", {{ style:{{ display:"flex", flexDirection:"column", gap:14, flex:1, minHeight:0 }} }},
      e("div", {{ className:"fig-box", style:{{ maxHeight:"42vh" }} }}, e("img", {{ src: IMGS[slide.img], alt:"2D PSF Montage" }})),
      e("div", {{ className:"grid-2 eq", style:{{ flex:"none" }} }},
        e("div", {{ className:"card" }},
          e("div", {{ style:{{ display:"flex", gap:6, flexWrap:"wrap", marginBottom:12 }} }},
            PSF_DATA.map((d, i) => e("button", {{ key:d.df, className: i===psfIdx ? "btn primary" : "btn", onClick:() => setPsfIdx(i) }}, `${{d.df}} Hz`))
          ),
          e("div", {{ style:{{ fontSize:"1.05rem", fontWeight:700, color:"#93c5fd" }} }}, `${{p.df}} Hz  ·  Q = ${{p.Q.toFixed(2)}} cycles  ·  ${{p.morph}}`),
          e("div", {{ style:{{ fontSize:"0.88rem", color:"var(--muted)", marginTop:6 }} }}, `Ring peak radius r_peak = ${{p.rpk.toFixed(2)}} mm  |  Centre vs +60 mm L2 = ${{p.si}}`)
        ),
        e("div", {{ className:"card" }},
          e(Bar, {{ label:"Outer FWHM [mm]", val:p.fwhm, max:60, color:"#58a6ff", suffix:" mm" }}),
          e(Bar, {{ label:"Relative Peak vs 0 Hz", val:p.pk * 100, max:100, color:"#34d399" }}),
          e(Bar, {{ label:"Center/Peak I(0)/I_max", val:p.c2p * 100, max:100, color: p.c2p < 0.85 ? "#f59e0b" : "#a78bfa" }})
        )
      )
    );
  }}

  if (slide.kind === "shim_explorer") {{
    const s = SHIM_DATA[shimKey];
    return e("div", {{ className:"grid-2" }},
      e("div", {{ className:"fig-box" }}, e("img", {{ src: IMGS[slide.img], alt:"Gate 6a Shimming" }})),
      e("div", {{ className:"card" }},
        e("div", {{ style:{{ display:"flex", gap:8, marginBottom:12, flexWrap:"wrap" }} }},
          [["uncentred","Uncentred"], ["f0","f0-Centred"], ["linear","Linear Shimmed"]].map(([k, lbl]) =>
            e("button", {{ key:k, className: shimKey===k ? "btn primary" : "btn", onClick:() => setShimKey(k) }}, lbl)
          )
        ),
        e("div", {{ style:{{ fontSize:"0.95rem", fontWeight:700, color:"#93c5fd", marginBottom:8 }} }}, `${{s.label}} · Brain med=${{s.med}}, std=${{s.std}}, SSIM=${{s.ssim}}`),
        e(Bar, {{ label:"Central Brain Core (<10 Hz, 220×220)", val:s.core220, color:"#34d399" }}),
        e(Bar, {{ label:"Central Brain Core (<10 Hz, 55×55 blk)", val:s.core55, color:"#60a5fa" }}),
        e(Bar, {{ label:"Full Brain Deep (>28 mm from cavity)", val:s.deep, color:"#a78bfa" }}),
        e(Bar, {{ label:"Peri-Cavity Sinus ROI (≤24 mm)", val:s.cav, color:"#f87171" }}),
        e(Bar, {{ label:"Global Image Rel L2 (220×220)", val:s.glob, color:"#f59e0b" }})
      )
    );
  }}

  if (slide.kind === "figure_split") {{
    const eqMap = {{
      6: String.raw`\text{{FWHM}} \approx 5.75\, Q\ \text{{mm}}\quad (Q \ge 1), \qquad Q_{{\text{{ring}}}} \in (0.49,\, 0.99)`,
      8: String.raw`\Delta f_\chi(x,y) \approx \underbrace{{f_0}}_{{\text{{0th}}}} + \underbrace{{g_x x + g_y y}}_{{\text{{1st (linear)}}}} + \underbrace{{c_2(x^2+y^2) + \Delta f_{{\text{{sinus}}}} }}_{{\ge\text{{2nd order (unshimmable)}}}}`,
      9: String.raw`\frac{{\|\Delta I_{{39}}\|_2}}{{\|\Delta I_{{18}}\|_2}} = \frac{{13.86\%}}{{9.32\%}} = 1.49 \approx \sqrt{{\frac{{39}}{{18}}}} = 1.47`,
    }};
    return e("div", {{ className:"grid-2" }},
      e("div", {{ className:"fig-box" }}, e("img", {{ src: IMGS[slide.img], alt:slide.title }})),
      e("div", {{ className:"card" }},
        eqMap[slide.id] && e(Tex, {{ display:true, tex: eqMap[slide.id] }}),
        e("ul", {{ className:"phys-list" }}, slide.bullets.map((b, i) => e("li", {{ key:i, style:{{ animationDelay:`${{i*0.08}}s` }} }}, b)))
      )
    );
  }}

  if (slide.kind === "roadmap") {{
    const items = [
      ["Deterministic GRE T2*", "R2 = R2* = 1/T2* with 1 isochromat/voxel gives clean macro-scale spiral blurring without stochastic Cauchy noise, but omits sub-voxel intravoxel phase-cancellation dropout."],
      ["Analytical Dephasing Upgrade", "Next phase: add per-voxel |∇B0| sinc/Gaussian echo-time attenuation from the 1 mm 3D dipole field to capture sinus dropout without 100+ sub-voxel spins."],
      ["Higher-Order B0 Mitigation", "Combine 2nd-order spherical-harmonic shimming (targeting the quadratic air-head dome) with model-based B0-corrected spiral reconstruction (PowerGrid / BART)."],
      ["7 T Fat Suppression", "FatSat / spectral-spatial water excitation is essential at 7 T since −1,043 Hz fat smears across 59 mm and scales as √N_fat (reaching 23.8% in orbital slices)."],
    ];
    return e("div", {{ className:"grid-2 eq" }}, items.map(([h, p], i) =>
      e("div", {{ key:i, className:"card", style:{{ animationDelay:`${{i*0.09}}s` }} }},
        e("h3", {{ style:{{ marginTop:0, color: i<2 ? "#f59e0b" : "#34d399" }} }}, h),
        e("p", {{ style:{{ margin:0, fontSize:"0.95rem", color:"#cbd5e1" }} }}, p)
      )
    ));
  }}

  // takeaways
  const tk = [
    ["1. Spiral PSF Ring Onset < Q = 1.3", "Single-peaked at 50 Hz (Q=0.49), already ring-like at 100 Hz (Q=0.99); FWHM grows linearly at ~5.75 mm/cycle up to 59.1 mm at 1,043 Hz. Target |Δf| ≤ 50 Hz."],
    ["2. f0 Tuning Rescues Core, Not Dome", "Removing the −50.6 Hz bulk head shift cuts brain-core error 4–8×, but 2nd-order quadratic dome + frontal sinus dipole require ≥2nd-order shims or B0-corrected recon."],
    ["3. Fat Shift Scales as √N_fat", "18 → 39 fat voxels scales global L2 by 1.49× (9.3% → 13.9%); 2 mm (78 fat, 8.4%) tightly brackets shipped 1 mm CS_slc90 (11.3%)."],
    ["4. Verified Convergence (4 → 2 → 1 mm)", "Fixing two JEMRIS solver bugs yields clean monotonic convergence (chi_f0 brain_deep 32.1% → 22.6% vs shipped 19.1%; SSIM 0.69–0.71 vs shipped 0.704)."],
  ];
  return e("div", {{ className:"grid-2 eq" }}, tk.map(([h, p], i) =>
    e("div", {{ key:i, className:"card", style:{{ animationDelay:`${{i*0.09}}s`, borderLeft:"4px solid var(--blue)" }} }},
      e("h3", {{ style:{{ marginTop:0, color:"#93c5fd" }} }}, h),
      e("p", {{ style:{{ margin:0, fontSize:"0.96rem" }} }}, p)
    )
  ));
}}

function formatTime(sec) {{
  const neg = sec < 0; const s = Math.abs(Math.floor(sec));
  const m = Math.floor(s / 60), r = s % 60;
  return `${{neg ? "−" : ""}}${{String(m).padStart(2,"0")}}:${{String(r).padStart(2,"0")}}`;
}}

function App() {{
  const isPresenter = new URLSearchParams(window.location.search).get("presenter") === "1";
  const [idx, setIdx] = useState(() => Number(localStorage.getItem("mri_deck_idx") || 0));
  const [showNotes, setShowNotes] = useState(false);
  const [showGrid, setShowGrid] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [slideSec, setSlideSec] = useState(0);
  const [running, setRunning] = useState(true);
  const chanRef = useRef(null);

  const go = (next) => {{
    const clamped = Math.max(0, Math.min(SLIDES.length - 1, next));
    setIdx(clamped);
    setSlideSec(0);
    localStorage.setItem("mri_deck_idx", String(clamped));
    if (chanRef.current) chanRef.current.postMessage({{ type: "slide", idx: clamped }});
  }};

  useEffect(() => {{
    let bc = null;
    try {{
      bc = new BroadcastChannel("mri_deck_sync");
      chanRef.current = bc;
      bc.onmessage = (ev) => {{
        if (ev.data && ev.data.type === "slide") {{ setIdx(ev.data.idx); setSlideSec(0); }}
      }};
    }} catch (err) {{}}
    const onStorage = (ev) => {{
      if (ev.key === "mri_deck_idx" && ev.newValue !== null) {{ setIdx(Number(ev.newValue)); setSlideSec(0); }}
    }};
    window.addEventListener("storage", onStorage);
    return () => {{ window.removeEventListener("storage", onStorage); if (bc) bc.close(); }};
  }}, []);

  useEffect(() => {{
    const onKey = (ev) => {{
      if (ev.target && ev.target.tagName === "INPUT") return;
      if (ev.key === "ArrowRight" || ev.key === " " || ev.key === "PageDown" || ev.key === "Enter") {{ ev.preventDefault(); go(idx + 1); }}
      else if (ev.key === "ArrowLeft" || ev.key === "PageUp") {{ ev.preventDefault(); go(idx - 1); }}
      else if (ev.key === "n" || ev.key === "N") setShowNotes(v => !v);
      else if (ev.key === "g" || ev.key === "G") setShowGrid(v => !v);
      else if (ev.key === "p" || ev.key === "P") window.open(window.location.pathname + "?presenter=1", "mri_presenter", "width=1280,height=780");
      else if (ev.key === "f" || ev.key === "F") {{
        if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(() => {{}});
        else document.exitFullscreen().catch(() => {{}});
      }}
      else if (ev.key === "Escape") {{ setShowGrid(false); setShowNotes(false); }}
    }};
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }}, [idx]);

  useEffect(() => {{
    if (!running) return;
    const t = setInterval(() => {{ setElapsed(s => s + 1); setSlideSec(s => s + 1); }}, 1000);
    return () => clearInterval(t);
  }}, [running]);

  const slide = SLIDES[idx];
  const nextSlide = SLIDES[Math.min(SLIDES.length - 1, idx + 1)];
  const remTotal = 20 * 60 - elapsed;
  const slideBudgetSec = Math.round(slide.timeMin * 60);

  if (isPresenter) {{
    return e("div", {{ className:"pres-root" }},
      e("div", {{ className:"topbar" }},
        e("div", {{ className:"left" }},
          e("span", {{ className:"tag-pill", style:{{ background:"rgba(52,211,153,0.16)", color:"#6ee7b7", borderColor:"#34d399" }} }}, "PRESENTER VIEW · SYNCED"),
          e("strong", {{ style:{{ color:"#fff" }} }}, `Slide ${{idx+1}} / ${{SLIDES.length}}: ${{slide.title}}`)
        ),
        e("div", {{ style:{{ display:"flex", gap:10, alignItems:"center" }} }},
          e("span", {{ style:{{ fontFamily:"monospace", fontSize:"1.05rem", fontWeight:800, color: remTotal < 120 ? "#f87171" : "#6ee7b7" }} }}, `20m Left: ${{formatTime(remTotal)}}`),
          e("span", {{ style:{{ fontFamily:"monospace", fontSize:"0.95rem", color: slideSec > slideBudgetSec ? "#f59e0b" : "#93c5fd" }} }}, `Slide: ${{formatTime(slideSec)}} / ${{formatTime(slideBudgetSec)}}`),
          e("button", {{ className:"btn", onClick:() => setRunning(r => !r) }}, running ? "Pause" : "Resume"),
          e("button", {{ className:"btn", onClick:() => {{ setElapsed(0); setSlideSec(0); }} }}, "Reset Timer")
        )
      ),
      e("div", {{ className:"pres-main" }},
        e("div", {{ className:"pres-col" }},
          e("div", {{ className:"pres-box", style:{{ flex:1 }} }},
            e("div", {{ style:{{ fontSize:"0.76rem", textTransform:"uppercase", color:"var(--muted)", marginBottom:6 }} }}, "Current Slide Preview"),
            e("h3", {{ style:{{ margin:"0 0 6px", color:"#fff" }} }}, slide.title),
            e("p", {{ style:{{ margin:"0 0 10px", color:"var(--muted)", fontSize:"0.88rem" }} }}, slide.subtitle),
            slide.img && e("img", {{ src: IMGS[slide.img], style:{{ maxWidth:"100%", maxHeight:"36vh", borderRadius:8, border:"1px solid var(--border)" }} }}),
            slide.bullets && e("ul", {{ style:{{ fontSize:"0.86rem", paddingLeft:18, marginTop:8 }} }}, slide.bullets.map((b,i) => e("li", {{ key:i }}, b)))
          )
        ),
        e("div", {{ className:"pres-col" }},
          e("div", {{ className:"pres-box", style:{{ flex:1.3, borderColor:"var(--blue)" }} }},
            e("div", {{ style:{{ fontSize:"0.76rem", textTransform:"uppercase", color:"#93c5fd", marginBottom:8, fontWeight:700 }} }}, `Speaker Notes (Budget: ${{slide.timeMin}} min)`),
            e("p", {{ style:{{ fontSize:"1.04rem", lineHeight:1.65, margin:0 }} }}, slide.notes)
          ),
          e("div", {{ className:"pres-box", style:{{ flex:0.7 }} }},
            e("div", {{ style:{{ fontSize:"0.76rem", textTransform:"uppercase", color:"var(--muted)", marginBottom:4 }} }}, "Up Next"),
            idx < SLIDES.length - 1
              ? e("div", null, e("strong", {{ style:{{ color:"#e2e8f0" }} }}, `${{idx+2}}. ${{nextSlide.title}}`), e("p", {{ style:{{ margin:"4px 0 0", fontSize:"0.84rem", color:"var(--muted)" }} }}, nextSlide.subtitle))
              : e("div", {{ style:{{ color:"#6ee7b7" }} }}, "End of deck — Q&A")
          )
        )
      ),
      e("div", {{ className:"pres-box", style:{{ margin:"0 16px 12px", display:"flex", alignItems:"center", gap:8, overflowX:"auto" }} }},
        e("button", {{ className:"btn", onClick:() => go(idx - 1), disabled: idx===0 }}, "← Prev"),
        e("button", {{ className:"btn primary", onClick:() => go(idx + 1), disabled: idx===SLIDES.length-1 }}, "Next →"),
        SLIDES.map((s, i) => e("button", {{ key:s.id, className: i===idx ? "btn primary" : "btn", onClick:() => go(i), style:{{ flexShrink:0 }} }}, `${{i+1}}`))
      )
    );
  }}

  return e("div", {{ className:"slide-stage" }},
    e("div", {{ className:"topbar" }},
      e("div", {{ className:"left" }},
        e("span", {{ className:"tag-pill" }}, slide.tag),
        e("span", null, `Slide ${{idx+1}} / ${{SLIDES.length}} · Budget ${{slide.timeMin}} min`)
      ),
      e("div", {{ style:{{ display:"flex", gap:8 }} }},
        e("a", {{ className:"btn", href:"index.html" }}, "← Full Report"),
        e("button", {{ className:"btn", onClick:() => setShowNotes(v => !v) }}, "Notes (N)"),
        e("button", {{ className:"btn", onClick:() => setShowGrid(v => !v) }}, "Grid (G)"),
        e("button", {{ className:"btn primary", onClick:() => window.open(window.location.pathname + "?presenter=1", "mri_presenter", "width=1280,height=780") }}, "Presenter View (P)")
      )
    ),
    e("div", {{ key:slide.id, className:"content" }},
      slide.kind !== "hero" && e("h2", {{ className:"slide-title" }}, slide.title),
      slide.kind !== "hero" && e("p", {{ className:"slide-sub" }}, slide.subtitle),
      e(SlideBody, {{ slide }})
    ),
    e("div", {{ className:"prog-wrap" }}, e("div", {{ className:"prog-bar", style:{{ width:`${{((idx+1)/SLIDES.length)*100}}%` }} }})),
    e("div", {{ className:"footer" }},
      e("span", null, "7 T Spiral-Out GRE Off-Resonance Physics · Use ← / → arrows (F: Fullscreen, P: Dual-Screen Presenter)"),
      e("div", {{ style:{{ display:"flex", gap:8, alignItems:"center" }} }},
        e("span", {{ style:{{ fontFamily:"monospace", marginRight:8 }} }}, `Timer: ${{formatTime(remTotal)}}`),
        e("button", {{ className:"btn", onClick:() => go(idx - 1), disabled: idx===0 }}, "← Prev"),
        e("button", {{ className:"btn primary", onClick:() => go(idx + 1), disabled: idx===SLIDES.length-1 }}, "Next →")
      )
    ),
    showNotes && e("div", {{ className:"notes-drawer" }},
      e("strong", {{ style:{{ color:"#93c5fd" }} }}, `Presenter Notes (Slide ${{idx+1}}, ${{slide.timeMin}} min): `),
      slide.notes
    ),
    showGrid && e("div", {{ className:"overview-modal", onClick:() => setShowGrid(false) }},
      e("div", {{ style:{{ display:"flex", justifyContent:"space-between", alignItems:"center" }} }},
        e("h2", {{ style:{{ margin:0 }} }}, "Slide Overview (Click any slide)"),
        e("button", {{ className:"btn", onClick:() => setShowGrid(false) }}, "Close (Esc)")
      ),
      e("div", {{ className:"overview-grid" }}, SLIDES.map((s, i) =>
        e("div", {{ key:s.id, className: i===idx ? "ov-card active" : "ov-card", onClick:(ev) => {{ ev.stopPropagation(); go(i); setShowGrid(false); }} }},
          e("div", {{ style:{{ fontSize:"0.74rem", color:"#93c5fd", fontWeight:700 }} }}, `${{i+1}}. ${{s.tag}} (${{s.timeMin}}m)`),
          e("div", {{ style:{{ fontWeight:700, marginTop:4 }} }}, s.title)
        )
      ))
    )
  );
}}

ReactDOM.createRoot(document.getElementById("root")).render(e(App));
</script>
</body>
</html>
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(HTML, encoding="utf-8")
print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.1f} KiB)")
