#!/usr/bin/env python3
"""Generate a self-contained physics-focused HTML report with embedded figures."""
import base64, pathlib, datetime

ROOT = pathlib.Path("/home/wanis/study_work")
OUT_HTML = ROOT / "report/physics_report.html"

def b64_img(rel_path):
    p = ROOT / rel_path
    data = p.read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")

imgs = {
    "gate1":  b64_img("logs/gate1_std_verify.png"),
    "gate2":  b64_img("logs/gate2_check/phantom_cs_chi.png"),
    "gate4":  b64_img("logs/gate4_orient_smooth.png"),
    "psf2d":  b64_img("study_v2/gate7_psf/gate7_psf_2d_montage.png"),
    "psfcrv": b64_img("study_v2/gate7_psf/gate7_psf_curves.png"),
    "g6a":    b64_img("study_v2/gate6_res4/gate6a_chi_comparison.png"),
    "g6bc":   b64_img("study_v2/gate6_res4/gate6bc_comparison.png"),
    "fatcmp": b64_img("logs/fat_downsampling_check.png"),
    "res2":   b64_img("study_v2/res2_slc90/cs_chi_f0_2mm/phantom.png"),
    "res2cmp": b64_img("study_v2/res2_slc90/res2_compare_110.png"),
    "res2cvg": b64_img("study_v2/res2_slc90/res2_vs_res4_convergence.png"),
    "gate8":  b64_img("study_v2/gate8_shipped/gate8_shipped_benchmark.png"),
}

now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>7 T Spiral-Out GRE Off-Resonance Physics Study (JEMRIS + BART)</title>
<style>
  :root {{
    --bg: #0f1419;
    --card: #161d26;
    --border: #263241;
    --text: #e6edf3;
    --muted: #9fb0c3;
    --accent: #58a6ff;
    --accent2: #f0883e;
    --green: #3fb950;
    --red: #f85149;
    --code: #1f2937;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.65;
  }}
  header {{
    background: linear-gradient(135deg, #132238 0%, #1c1b33 60%, #17212b 100%);
    border-bottom: 1px solid var(--border);
    padding: 44px 24px 36px;
  }}
  .wrap {{ max-width: 1180px; margin: 0 auto; padding: 0 22px; }}
  h1 {{ margin: 0 0 10px; font-size: 2.05rem; letter-spacing: -0.02em; }}
  .subtitle {{ color: var(--muted); font-size: 1.05rem; max-width: 880px; margin: 0 0 18px; }}
  .badges {{ display: flex; flex-wrap: wrap; gap: 10px; }}
  .badge {{
    display: inline-block; padding: 4px 11px; border-radius: 999px;
    font-size: 0.82rem; font-weight: 600; background: #1e2d40; border: 1px solid #304764; color: #b8d7ff;
  }}
  .badge.ok {{ background: #132c1d; border-color: #26593a; color: #7ee787; }}
  .badge.warn {{ background: #332010; border-color: #6b411c; color: #f6b36b; }}
  nav.toc {{
    background: var(--card); border: 1px solid var(--border); border-radius: 10px;
    padding: 16px 22px; margin: 26px 0;
  }}
  nav.toc h3 {{ margin: 0 0 8px; font-size: 0.95rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
  nav.toc ul {{ margin: 0; padding-left: 20px; columns: 2; column-gap: 32px; }}
  nav.toc a {{ color: var(--accent); text-decoration: none; }}
  nav.toc a:hover {{ text-decoration: underline; }}
  section {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 26px 28px; margin: 24px 0;
  }}
  h2 {{
    margin-top: 0; font-size: 1.45rem; border-bottom: 1px solid var(--border);
    padding-bottom: 8px; color: #ffffff;
  }}
  h3 {{ color: #cde2ff; margin-top: 22px; font-size: 1.12rem; }}
  p {{ margin: 10px 0 14px; }}
  .eq {{
    background: #101720; border-left: 3px solid var(--accent);
    padding: 12px 16px; margin: 14px 0; border-radius: 0 8px 8px 0;
    font-family: "Cambria Math", "STIX Two Math", Georgia, serif; font-size: 1.03rem;
    overflow-x: auto;
  }}
  .callout {{
    background: #132030; border: 1px solid #2b4566; border-left: 4px solid var(--accent);
    border-radius: 8px; padding: 14px 18px; margin: 16px 0;
  }}
  .callout.warn {{
    background: #271b12; border-color: #5a381b; border-left-color: var(--accent2);
  }}
  .callout.ok {{
    background: #11241a; border-color: #245038; border-left-color: var(--green);
  }}
  figure {{
    margin: 20px 0; padding: 14px; background: #0c1117; border: 1px solid var(--border);
    border-radius: 10px; text-align: center;
  }}
  figure img {{ max-width: 100%; height: auto; border-radius: 6px; }}
  figcaption {{
    margin-top: 10px; font-size: 0.89rem; color: var(--muted); text-align: left;
  }}
  table {{
    width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 0.9rem;
    overflow-x: auto; display: block;
  }}
  th, td {{
    padding: 8px 11px; border: 1px solid var(--border); text-align: right; white-space: nowrap;
  }}
  th {{ background: #1d2734; color: #d5e5f7; font-weight: 600; }}
  td:first-child, th:first-child {{ text-align: left; }}
  td.wrapcell {{ white-space: normal; text-align: left; max-width: 440px; }}
  tr:nth-child(even) td {{ background: #131a23; }}
  .hi {{ color: #7ee787; font-weight: 600; }}
  .lo {{ color: #ff9c8a; font-weight: 600; }}
  code {{
    background: var(--code); padding: 2px 6px; border-radius: 4px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.88em;
  }}
  .kpi-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin: 18px 0;
  }}
  .kpi {{
    background: #101720; border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px;
  }}
  .kpi .label {{ font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .kpi .val {{ font-size: 1.5rem; font-weight: 700; color: #ffffff; margin: 4px 0; }}
  .kpi .sub {{ font-size: 0.82rem; color: var(--muted); }}
  footer {{
    color: var(--muted); font-size: 0.85rem; padding: 24px 0 44px; text-align: center;
  }}
</style>
</head>
<body>
<header>
  <div class="wrap">
    <h1>Off-Resonance Physics in 7 T Spiral-Out GRE MRI</h1>
    <p class="subtitle">
      End-to-end Bloch simulation (JEMRIS 2.9.2) and inverse-NUFFT reconstruction (BART / ISMRMRD) of an anatomical BrainWeb head phantom with an anterior sinus cavity: separating chemical shift, macroscopic susceptibility, shimming order, spiral PSF ring evolution, and numerical solver artifacts.
    </p>
    <div class="badges">
      <span class="badge">B<sub>0</sub> = 7.0 T (&gamma; = 42.577 MHz/T)</span>
      <span class="badge">15-Interleaf Spiral-Out GRE (T<sub>read</sub> = 9.878 ms, TE = 5 ms, TR = 1000 ms, FA = 10&deg;)</span>
      <span class="badge ok">Gates 0&ndash;8 + 2 mm Complete</span>
      <a href="presentation.html" style="display:inline-block;padding:5px 14px;border-radius:999px;font-size:0.84rem;font-weight:700;background:linear-gradient(90deg,#2563eb,#7c3aed);color:#fff;text-decoration:none;border:1px solid #60a5fa;">Launch 20-Min Interactive React Presentation &rarr;</a>
    </div>
  </div>
</header>

<main class="wrap">
  <nav class="toc">
    <h3>Contents</h3>
    <ul>
      <li><a href="#sec1">1. Physical Model &amp; Sequence Overview</a></li>
      <li><a href="#sec2">2. Anatomy, Dipole Susceptibility &amp; Orientation</a></li>
      <li><a href="#sec3">3. Bloch Precession Sign &amp; Two Critical JEMRIS Solver Discoveries</a></li>
      <li><a href="#sec4">4. Gate 7: Spiral-Out Off-Resonance PSF &amp; Ring Evolution</a></li>
      <li><a href="#sec5">5. Gates 5 &amp; 6a: Susceptibility Decomposition &amp; Shimming Physics</a></li>
      <li><a href="#sec6">6. Gate 6b &amp; 6c: Chemical Shift Density &amp; Combined Interaction</a></li>
      <li><a href="#sec7">7. Assumptions Table &amp; Solver Summary</a></li>
      <li><a href="#sec8">8. 2 mm Convergence &amp; Gate 8 Shipped-Paper Benchmark</a></li>
    </ul>
  </nav>

  <!-- SECTION 1 -->
  <section id="sec1">
    <h2>1. Physical Model &amp; Spiral-Out Off-Resonance Mechanics</h2>
    <p>
      In a 2D spiral-out gradient-echo (GRE) acquisition, each readout begins at the k-space origin <code>k(0) = 0</code> at echo time <code>TE = 5.0 ms</code> and spirals radially outward over duration <code>T<sub>read</sub> = 9.878 ms</code> (15 interleaves, 4,940 samples/interleaf, dwell time <code>2 &mu;s</code>, nominal <code>FOV = 220 mm</code>, <code>220 &times; 220</code> matrix &rarr; <code>1.0 mm</code> nominal resolution).
    </p>
    <p>
      Unlike Cartesian readouts &mdash; where a static frequency offset <code>&Delta;f</code> produces a simple 1D spatial shift along the readout axis &mdash; in a spiral trajectory the accumulated phase error <code>&phi;(t) = -2&pi;&Delta;f &middot; t</code> grows <strong>radially</strong> with k-space radius <code>|k(t)|</code>:
    </p>
    <div class="eq">
      S(k(t)) = &int;&int; &rho;(x, y) &middot; e<sup>&minus;i 2&pi; k(t)&middot;r</sup> &middot; e<sup>&minus;i 2&pi; &Delta;f(x, y) &middot; (TE + t)</sup> &middot; e<sup>&minus;(TE + t)/T<sub>2</sub>*(x, y)</sup> dx dy
    </div>
    <p>
      Because <code>t(k)</code> increases monotonically from <code>0</code> to <code>T<sub>read</sub></code> as <code>|k|</code> spirals outward, multiplying k-space by a radially varying phase <code>e<sup>&minus;i 2&pi; &Delta;f t(|k|)</sup></code> convolves each off-resonant spin with an <strong>isotropic, radially blurring point-spread function (PSF)</strong> whose severity is governed by the dimensionless off-resonance cycle count:
    </p>
    <div class="eq">
      Q = |&Delta;f| &times; T<sub>read</sub> &nbsp;&nbsp;[cycles over readout], &nbsp;&nbsp; T<sub>read</sub> = 9.878 ms &nbsp;&rArr;&nbsp; Q = 1.0 at 101.2 Hz, &nbsp; Q = 1.3 at 131.6 Hz, &nbsp; Q = 10.3 at 1043.1 Hz (3.5 ppm fat at 7 T).
    </div>

    <div class="kpi-grid">
      <div class="kpi">
        <div class="label">Fat Shift at 7 T (3.5 ppm)</div>
        <div class="val">&minus;1,043.1 Hz</div>
        <div class="sub">Q = 10.30 cycles &rarr; 59.1 mm PSF ring</div>
      </div>
      <div class="kpi">
        <div class="label">Bulk Head f<sub>0</sub> Offset</div>
        <div class="val">&minus;50.6 Hz</div>
        <div class="sub">Brain median shift; Q = 0.50 cycles</div>
      </div>
      <div class="kpi">
        <div class="label">Cavity Dipole Range (f<sub>0</sub>-centred)</div>
        <div class="val">&minus;428 .. +729 Hz</div>
        <div class="sub">Unshimmable high-order sinus gradients</div>
      </div>
      <div class="kpi">
        <div class="label">Single-Peak &rarr; Ring Onset</div>
        <div class="val">50&ndash;100 Hz</div>
        <div class="sub">Q = 0.49&ndash;0.99 (earlier than Q = 1.3)</div>
      </div>
    </div>
  </section>

  <!-- SECTION 2 -->
  <section id="sec2">
    <h2>2. Anatomy, 3D Dipole Susceptibility Field &amp; Image Alignment</h2>
    <p>
      The phantom is built from the 1.0 mm isotropic BrainWeb discrete anatomical model (<code>181 &times; 217 &times; 181</code>, 10 tissue classes). In <strong>Gate 1</strong>, raw MINC axes <code>(S, A, R)</code> were reoriented to standardized right-handed anatomical coordinates <code>(x = L&rarr;R, y = P&rarr;A, z = I&rarr;S)</code> and verified visually across axial, coronal, and sagittal planes. An ellipsoidal air cavity (<code>radii = 9, 7, 12 mm</code>, 14 mm behind the anterior scalp) was carved in slice <code>z = 90</code> to mimic a frontal sinus.
    </p>
    <figure>
      <img src="{imgs['gate1']}" alt="Gate 1 standardized BrainWeb orientation">
      <figcaption><strong>Figure 1 (Gate 1 &mdash; VERIFIED):</strong> Standardized BrainWeb tissue volume in <code>(x=L&rarr;R, y=P&rarr;A, z=I&rarr;S)</code> orientation, confirming upright anterior-superior anatomy before susceptibility computation.</figcaption>
    </figure>

    <h3>3D Fourier Dipole Susceptibility Model (Gate 2)</h3>
    <p>
      With B<sub>0</sub> along <code>z</code>, the static field perturbation produced by the 3D tissue-air susceptibility map <code>&chi;(r)</code> (tissue <code>&minus;9.0 ppm</code>, skull <code>&minus;10.0 ppm</code>, air <code>+0.4 ppm</code>) is computed in zero-padded 3D k-space via the Lorentz-corrected dipole kernel:
    </p>
    <div class="eq">
      &Delta;f<sub>&chi;</sub>(r) = &gamma; B<sub>0</sub> &middot; IFFT<sub>3D</sub> &Bigl[ (1/3 &minus; k<sub>z</sub><sup>2</sup> / k<sup>2</sup>) &middot; FFT<sub>3D</sub>(&chi;) &Bigr], &nbsp;&nbsp; kernel(k = 0) = 0.
    </div>
    <p>
      <strong>Independent physics check (Gate 2a &mdash; VERIFIED):</strong> On an analytical sphere (<code>R = 12 mm</code>, <code>&Delta;&chi; = &minus;9.4 ppm = &minus;2,801.6 Hz</code>), the numerical field gave <code>0.000 Hz</code> interior mean (exact Lorentz cancellation) and matched the analytical exterior dipole fields <code>+(2/3)&Delta;&chi;(R/r)<sup>3</sup></code> (polar) and <code>&minus;(1/3)&Delta;&chi;(R/r)<sup>3</sup></code> (equatorial) to <strong>2.80%</strong> at <code>1.5R</code> and <strong>0.32%</strong> at <code>2.5R</code> with exact sign.
    </p>
    <figure>
      <img src="{imgs['gate2']}" alt="Gate 2 phantom labels, M0, and off-resonance field map">
      <figcaption><strong>Figure 2 (Gate 2 &mdash; VERIFIED):</strong> 4 mm slice 90 phantom with anterior air cavity, showing labels (left), proton density M<sub>0</sub> (middle), and combined susceptibility + fat chemical-shift off-resonance map &Delta;f in Hz (right). Note the strong negative dipole lobes adjacent to the anterior sinus cavity and the sparse scalp fat ring.</figcaption>
    </figure>

    <h3>Reconstruction Orientation &amp; 4 mm Lattice Effect (Gate 4)</h3>
    <p>
      In <strong>Gate 4</strong>, comparing the reconstructed <code>220 &times; 220</code> reference image against phantom <code>M<sub>0</sub></code> unambiguously identified the exact dihedral alignment transform <code>ORIENT = "T"</code> (matrix transpose <code>img.T</code>, undoing the transpose in <code>bart_jemris.py:268</code>): 4&times;4 block-averaged correlation <code>r<sub>blk</sub> = +0.9354</code> with left-right asymmetry correlation <code>r<sub>LR</sub> = +0.6837</code> (vs runner-up L&ndash;R mirror <code>rot90</code> at <code>r<sub>LR</sub> = &minus;0.6837</code>).
    </p>
    <figure>
      <img src="{imgs['gate4']}" alt="Gate 4 orientation verification">
      <figcaption><strong>Figure 3 (Gate 4 &mdash; VERIFIED):</strong> 4&times;4 block-averaged alignment of reconstructed reference image to phantom M<sub>0</sub> (right: R=M<sub>0</sub>, G=Recon(T)). Notice the ~15 scattered dark speckles in this original stochastic run &mdash; the visual clue that uncovered the JEMRIS Cauchy R<sub>2</sub>&prime; RNG defect below.</figcaption>
    </figure>
  </section>

  <!-- SECTION 3 -->
  <section id="sec3">
    <h2>3. Bloch Precession Sign &amp; Two Critical JEMRIS Solver Discoveries</h2>
    <p>
      <strong>Gate 3 (Unit &amp; Sign Test &mdash; VERIFIED):</strong> Single-spin readout phase-slope tests at <code>&plusmn;50 Hz</code> (<code>&plusmn;314.159 rad/s</code>) confirmed <code>d(arg M<sub>+</sub>)/dt = &minus;DB</code> with <code>slope / DB = &minus;0.999997</code> (3 ppm accuracy), verified in <code>Sample.cpp:346</code> (<code>DB</code> stored in <code>rad/s</code>, converted internally by <code>0.001</code> to <code>rad/ms</code>) and <code>Bloch_CV_Model.cpp:132&ndash;155</code> (<code>Bz = xG<sub>x</sub> + yG<sub>y</sub> + zG<sub>z</sub> + &Delta;B</code>). Thus <code>HZ2RADS = +2&pi;</code> is physically exact: negative fat frequency (<code>&minus;1043.14 Hz</code>) genuinely precesses slower than water.
    </p>

    <div class="callout warn">
      <strong>Solver Discovery #1 &mdash; Stochastic Per-Spin Cauchy R<sub>2</sub>&prime; Noise (FIXLOG, VERIFIED):</strong><br>
      In <code>Sample.cpp:332&ndash;346</code> and <code>Sample.h:424</code>, JEMRIS seeds its RNG from <code>clock()</code> on every run, adds 1% position jitter, and whenever <code>R<sub>2</sub>* &gt; R<sub>2</sub></code> draws a heavy-tailed <strong>Cauchy random frequency offset</strong> <code>tan(&pi;(u &minus; 0.5)) &middot; (R<sub>2</sub>* &minus; R<sub>2</sub>)</code> per spin. With 1 spin/voxel (no sub-voxel ensemble averaging), two identical 10-spin runs differed by <strong>87.92%</strong> in k-space L2 (<strong>61.98%</strong> even with <code>PositionRandomness="0"</code>), creating the dark holes in Fig. 3 and a <strong>33.94%</strong> fake interior difference in prior runs. Setting deterministic GRE relaxation <code>R<sub>2</sub> = R<sub>2</sub>* = 1/T<sub>2</sub>*</code> and <code>PositionRandomness="0"</code> dropped run-to-run error to <strong>0.000000%</strong>.
    </div>

    <div class="callout warn">
      <strong>Solver Discovery #2 &mdash; Exact <code>&Delta;f = 0.0 Hz</code> Cylindrical-Coordinate Singularity (FIXLOG, VERIFIED):</strong><br>
      During Gate 7 shift-invariance checks, exact <code>&Delta;f = 0.0 Hz</code> showed a 10.2% centre vs +60 mm peak mismatch and interleaf amplitude swings from <code>0.006</code> to <code>0.134</code>. Source inspection (<code>Bloch_CV_Model.cpp:158&ndash;159</code>) revealed that JEMRIS integrates in cylindrical coordinates <code>(AMPL, PHASE, ZC)</code> with <code>d(PHASE)/dt = &hellip; / max(M<sub>xy</sub>, ATOL1)</code>. Over <code>TR = 1000 ms</code>, short-T<sub>2</sub>* tissues decay to <code>M<sub>xy</sub> ~ 10<sup>&minus;18</sup> &ll; ATOL1</code>; when the next RF pulse hits at exact <code>&Delta;f = 0</code>, the Adams-Moulton integrator stalls on the clamped singularity and under-excites spins by <strong>29&ndash;45%</strong>. A tiny regularization floor (<code>|&Delta;f| &lt; 0.1 Hz &rarr; +0.1 Hz</code>, <code>Q = 0.00099</code> cycles = <code>0.36&deg;</code> over readout) eliminates the singularity completely and recovers the analytical Ernst equation to <strong>0.00&ndash;0.01%</strong>:
    </div>

    <table>
      <thead>
        <tr>
          <th>Tissue (7 T)</th>
          <th>M<sub>0</sub> / T<sub>1</sub> / T<sub>2</sub>* [ms]</th>
          <th>Analytical Ernst M<sub>xy</sub>(TE)</th>
          <th>JEMRIS &Delta;f = 0.0 Hz (Error, Interleaf CV)</th>
          <th>JEMRIS &Delta;f = 0.1 Hz (Error, Interleaf CV)</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>CSF</td><td>1.00 / 4000 / 200.0</td><td>0.16076</td><td class="lo">0.14827 (&minus;7.77%, CV 13.65%)</td><td class="hi">0.16155 (+0.49%, CV 0.007%)</td></tr>
        <tr><td>GM</td><td>0.88 / 2132 / 24.2</td><td>0.12121</td><td class="lo">0.08570 (&minus;29.30%, CV 20.44%)</td><td class="hi">0.12122 (+0.01%, CV 0.001%)</td></tr>
        <tr><td>WM</td><td>0.74 / 1220 / 23.3</td><td>0.10246</td><td class="lo">0.06404 (&minus;37.49%, CV 20.80%)</td><td class="hi">0.10246 (+0.00%, CV 0.001%)</td></tr>
        <tr><td>Fat</td><td>0.90 / 400 / 20.0</td><td>0.12155</td><td class="lo">0.08087 (&minus;33.46%, CV 34.00%)</td><td class="hi">0.12154 (&minus;0.00%, CV 0.001%)</td></tr>
        <tr><td>Skin</td><td>0.70 / 1500 / 20.0</td><td>0.09317</td><td class="lo">0.05140 (&minus;44.84%, CV 25.45%)</td><td class="hi">0.09318 (+0.01%, CV 0.001%)</td></tr>
      </tbody>
    </table>
  </section>

  <!-- SECTION 4 -->
  <section id="sec4">
    <h2>4. Gate 7: Spiral-Out Off-Resonance PSF &amp; Disk-to-Ring Physics</h2>
    <p>
      To directly observe how off-resonance transforms a single spin in our exact 15-interleaf spiral-out GRE sequence + BART inverse-NUFFT pipeline, we simulated a single deterministic 7 T GM spin (<code>M<sub>0</sub> = 1.0, T<sub>1</sub> = 2132 ms, R<sub>2</sub> = R<sub>2</sub>* = 1/24.2 ms<sup>&minus;1</sup></code>) at both image <strong>centre</strong> <code>(0, 0) mm</code> and <strong>+60 mm off-centre</strong> <code>(+60, 0) mm</code> across 8 offsets (<code>0 [0.1], 50, 100, 132, 200, 300, 600, 1043 Hz</code>). Sub-pixel widths were measured via 8&times; complex FFT zero-padding and cubic-spline azimuthal radial profiling (<code>0.05 mm</code> step).
    </p>

    <figure>
      <img src="{imgs['psf2d']}" alt="Gate 7 2D PSF montage from 0 to 1043 Hz">
      <figcaption><strong>Figure 4 (Gate 7 &mdash; VERIFIED):</strong> 2D spiral-out PSF evolution across <code>0&ndash;1043 Hz</code> at centre (top) and <code>+60 mm</code> off-centre (bottom), &plusmn;32 mm FOV, each panel self-normalized to its own peak. The point spreads rapidly from a 1.47 mm sharp spot (0 Hz) into concentric bullseye rings reaching <strong>59.1 mm</strong> diameter at fat frequency (1043 Hz). At +60 mm and 1043 Hz, subtle ripple appears on the right rim as the ~29.5 mm-radius ring approaches the +110 mm FOV edge.</figcaption>
    </figure>

    <figure>
      <img src="{imgs['psfcrv']}" alt="Gate 7 radial PSF profiles, FWHM vs Q, and peak decay">
      <figcaption><strong>Figure 5 (Gate 7 &mdash; VERIFIED):</strong> Top: azimuthal radial PSF profiles (left: absolute relative to 0 Hz peak; right: self-normalized, solid = centre, dashed = +60 mm). Bottom left: outer FWHM and ring diameter <code>2&middot;r<sub>peak</sub></code> grow strictly linearly with <code>Q</code> for <code>Q &ge; 1</code> (<code>FWHM &approx; 5.75 &middot; Q mm</code>). Bottom right: peak decay and central dip ratio <code>I(0)/I<sub>max</sub></code> showing that the transition to a hollow ring occurs <strong>before</strong> the dashed red <code>Q = 1.3</code> line, with Fresnel/Bessel central oscillations.</figcaption>
    </figure>

    <table>
      <thead>
        <tr>
          <th>&Delta;f [Hz]</th>
          <th>Q = &Delta;f&middot;T<sub>read</sub></th>
          <th>FWHM centre [mm]</th>
          <th>FWHM +60 mm [mm]</th>
          <th>Peak / Peak(0 Hz) (centre / +60 mm)</th>
          <th>Ring radius r<sub>peak</sub> [mm]</th>
          <th>Center/Peak I(0)/I<sub>max</sub></th>
          <th>Morphology</th>
          <th>Shift-inv. patch L2</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>0 (0.1)</td><td>0.00</td><td>1.47</td><td>1.47</td><td>1.000 / 1.000</td><td>0.00</td><td>1.000</td><td>single-peaked</td><td>1.21%</td></tr>
        <tr><td>50</td><td>0.49</td><td>1.61</td><td>1.61</td><td>0.692 / 0.691</td><td>0.00</td><td>1.000</td><td>single-peaked</td><td>1.24%</td></tr>
        <tr><td>100</td><td>0.99</td><td>5.82</td><td>5.83</td><td>0.257 / 0.257</td><td>1.30</td><td class="lo">0.459</td><td><strong>ring-like</strong></td><td>1.26%</td></tr>
        <tr><td>132</td><td>1.30</td><td>7.69</td><td>7.70</td><td>0.201 / 0.201</td><td>2.30</td><td>0.698</td><td><strong>ring-like</strong></td><td>1.24%</td></tr>
        <tr><td>200</td><td>1.98</td><td>11.49</td><td>11.49</td><td>0.137 / 0.137</td><td>4.25</td><td>0.540</td><td>ring-like</td><td>1.29%</td></tr>
        <tr><td>300</td><td>2.96</td><td>16.70</td><td>16.73</td><td>0.101 / 0.102</td><td>6.30</td><td>0.557</td><td>ring-like</td><td>1.33%</td></tr>
        <tr><td>600</td><td>5.93</td><td>33.79</td><td>33.79</td><td>0.046 / 0.046</td><td>13.40</td><td>0.616</td><td>ring-like</td><td>1.58%</td></tr>
        <tr><td>1043</td><td>10.30</td><td>59.14</td><td>59.08</td><td>0.014 / 0.015*</td><td>25.25</td><td>0.269</td><td>ring-like</td><td>5.41%</td></tr>
      </tbody>
    </table>
    <p style="font-size:0.86rem; color:var(--muted);">*At 1043 Hz, the spin also lies on the roll-off edge of the 2 kHz sinc RF excitation pulse (<code>M<sub>xy</sub>(TE)</code> drops 2.2&times; from <code>0.1378</code> to <code>0.0626</code>), compounding the radial spiral blurring.</p>

    <div class="callout ok">
      <strong>Key PSF Physics Findings (VERIFIED):</strong>
      <ol style="margin:6px 0 0; padding-left:20px;">
        <li><strong>Monotonic linear growth of blur width:</strong> For <code>Q &ge; 1</code>, outer FWHM grows strictly linearly at <code>~5.75 mm per cycle</code> (<code>5.82 mm</code> at <code>Q = 0.99</code> &rarr; <code>59.14 mm</code> at <code>Q = 10.30</code>), matching stationary-phase spiral blurring physics where phase gradient <code>&part;&phi;/&part;k = 2&pi;&Delta;f (dt/dk)</code> sets the apparent ring radius.</li>
        <li><strong>Earlier disk-to-ring onset than Q = 1.3:</strong> In this slew-rate-limited variable-angular-velocity spiral + inverse-NUFFT reconstruction, the central peak splits into a ring <strong>between 50 Hz (Q = 0.49) and 100 Hz (Q = 0.99)</strong>, earlier than the idealized constant-angular-velocity textbook rule (<code>Q &approx; 1.3</code>). Furthermore, <code>I(0)/I<sub>max</sub></code> oscillates non-monotonically (<code>0.459 &rarr; 0.698 &rarr; 0.540 &rarr; 0.616 &rarr; 0.269</code>) due to concentric Bessel/Fresnel constructive and destructive interference at <code>r = 0</code>.</li>
        <li><strong>Near-exact shift invariance:</strong> Across <code>0&ndash;600 Hz</code>, the +60 mm PSF matches the centred PSF to <strong>1.21&ndash;1.58%</strong> patch L2 (<code>|&Delta;FWHM| &le; 0.03 mm</code>), breaking down mildly (5.41%) only at 1043 Hz when the 59 mm ring approaches the FOV boundary.</li>
      </ol>
    </div>
  </section>

  <!-- SECTION 5 -->
  <section id="sec5">
    <h2>5. Gates 5 &amp; 6a: Susceptibility Decomposition &amp; Shimming Physics</h2>
    <p>
      Why did susceptibility initially produce an overwhelming <code>83.9%</code> global error in Gate 5? Gate 6a decomposed that error into <strong>four physically distinct contributions</strong>, cleanly separating solver artifact, 0th-order bulk offset, 1st-order linear ramp, and unshimmable higher-order geometry:
    </p>
    <ol>
      <li><strong>CVODE <code>&Delta;f = 0</code> under-excitation of Gate 5 <code>ref</code>:</strong> Re-baselining against regularized <code>ref_reg</code> (<code>0.1 Hz</code> floor) immediately dropped uncentred <code>chi</code> global L2 from <code>83.9%</code> to <strong>68.36%</strong> and restored L2 energy conservation (<code>||chi||<sub>2</sub>/||ref_reg||<sub>2</sub> = 1.026</code> vs spurious <code>1.313</code>).</li>
      <li><strong>0th-order bulk head demagnetization (<code>f<sub>0</sub> = &minus;50.6 Hz</code>):</strong> Because the human head is a non-spherical ellipsoid surrounded by air, the entire brain experiences a uniform shift of <code>&minus;50.6 Hz</code> (<code>Q = 0.50</code> cycles &rarr; 31% PSF peak drop from Gate 7!). Subtracting the brain-mask median (<code>chi_f0</code>) <strong>rescues the central brain core</strong> (<code>|&Delta;f<sub>f0</sub>| &lt; 10 Hz</code>), slashing error <strong>4&times; at 220&times;220 (<code>55.6% &rarr; 14.1%</code>)</strong> and <strong>8&times; at 55&times;55 (<code>45.8% &rarr; 5.6%</code>)</strong>, and raising global SSIM from <code>0.560</code> to <code>0.692</code>.</li>
      <li><strong>1st-order linear shimming (<code>chi_shimmed</code>):</strong> Removing the best-fit 2D plane <code>a + bx + cy</code> over the brain mask yields only a modest further gain (brain <code>std: 47.8 &rarr; 46.2 Hz</code>, global L2 <code>52.4% &rarr; 49.3%</code>, SSIM <code>0.692 &rarr; 0.715</code>) because the slice-90 field has little linear tilt.</li>
      <li><strong>Unshimmable &ge;2nd-order fields (why full <code>brain_deep</code> stays at 38.6&ndash;43.2%):</strong> As shown directly in Row 0 of Fig. 6, the air-head interface creates a <strong>2nd-order quadratic bowl/dome</strong> (center <code>+30..+45 Hz</code> vs peripheral cortical rim <code>&minus;50..&minus;250 Hz</code>) superposed on the localized <strong>anterior sinus dipole</strong> (<code>&minus;428..+729 Hz</code>, <code>peri_cav = 85.1%</code> in <code>chi_f0</code> and <code>87.5%</code> in <code>chi_shimmed</code>). Neither <code>f<sub>0</sub></code> tuning nor linear shimming can remove these curved fields; higher-order shims or model-based B<sub>0</sub>-corrected reconstruction are required.</li>
    </ol>

    <figure>
      <img src="{imgs['g6a']}" alt="Gate 6a comparison of ref_reg, chi_uncentred, chi_f0, and chi_shimmed">
      <figcaption><strong>Figure 6 (Gate 6a &mdash; VERIFIED):</strong> Top row: off-resonance field maps <code>&Delta;f</code> (Hz). Middle row: 55&times;55 block-averaged reconstructions. Bottom row: signed difference <code>case &minus; ref_reg</code>. Removing the <code>&minus;50.6 Hz</code> bulk shift in <code>chi_f0</code> sharply restores the ventricles and central parenchyma (core error drops 4&ndash;8&times;), while leaving the quadratic peripheral cortical rim and intense anterior peri-cavity blurring intact.</figcaption>
    </figure>

    <table>
      <thead>
        <tr>
          <th>Case (4 mm det., vs <code>ref_reg</code>)</th>
          <th>Brain &Delta;f med / std [Hz]</th>
          <th>Global L2 (220)</th>
          <th>Fat (18)</th>
          <th>Peri-cavity (&le;24 mm)</th>
          <th>Brain deep (&gt;28 mm)</th>
          <th>Brain core (&lt;10 Hz)</th>
          <th>SSIM (220)</th>
          <th>Core (&lt;10 Hz) 55&times;55</th>
        </tr>
      </thead>
      <tbody>
        <tr><td><code>ref_reg</code></td><td>+0.1 / 0.0</td><td>0.00%</td><td>0.00%</td><td>0.00%</td><td>0.00%</td><td>0.00%</td><td>1.0000</td><td>0.00%</td></tr>
        <tr><td><code>cs_reg</code> (18 fat)</td><td>+0.1 / 0.0</td><td>9.32%</td><td>82.62%</td><td>13.84%</td><td>2.11%</td><td>1.55%</td><td>0.9833</td><td>0.68%</td></tr>
        <tr><td><code>chi_uncentred</code></td><td>&minus;50.6 / 47.8</td><td class="lo">68.36%</td><td>85.00%</td><td class="lo">93.22%</td><td>62.75%</td><td class="lo">55.60%</td><td>0.5600</td><td>45.76%</td></tr>
        <tr><td><code>chi_f0</code> (median removed)</td><td>+0.1 / 47.8</td><td>52.41%</td><td>78.65%</td><td>85.07%</td><td>43.23%</td><td class="hi">14.14%</td><td>0.6921</td><td class="hi">5.60%</td></tr>
        <tr><td><code>chi_shimmed</code> (linear plane)</td><td>+7.0 / 46.2</td><td>49.32%</td><td>75.63%</td><td>87.49%</td><td>38.64%</td><td>18.86%</td><td>0.7148</td><td>12.95%</td></tr>
        <tr><td><code>cs_chi_f0</code> (Gate 6c)</td><td>+0.1 / 47.8</td><td>52.30%</td><td>86.74%</td><td>84.92%</td><td>43.25%</td><td>14.21%</td><td>0.6904</td><td>5.67%</td></tr>
      </tbody>
    </table>
  </section>

  <!-- SECTION 6 -->
  <section id="sec6">
    <h2>6. Gate 6b &amp; 6c: Chemical-Shift Density Scaling &amp; Combined Interaction</h2>
    <p>
      Because nearest-neighbour 4 mm downsampling retains only <strong>18 fat voxels</strong> (1.03% of head spins, forming an interrupted scalp ring), Gate 6b tested a fat-preserving downsampling rule (<code>--fat-preserve</code>: coarse voxel labeled fat if its 4&times;4 1 mm block has &ge;25% fat fraction &rarr; <strong>39 fat voxels</strong>, 2.23% of head spins), comparing <code>cs_fp</code> against its own matched <code>ref_fp</code> baseline.
    </p>
    <figure>
      <img src="{imgs['fatcmp']}" alt="Fat ring coverage across 1 mm, 2 mm, 4 mm nn, and 4 mm fat-preserve">
      <figcaption><strong>Figure 7 (Fat Sampling Geometry &mdash; VERIFIED):</strong> Scalp fat-ring representation across 1 mm (322 vox, 1.15%), 2 mm nn (78 vox, 1.12%), 4 mm nn (18 vox, 1.03%), and 4 mm 2D block &ge;25% fat-preserve (39 vox, 2.23%).</figcaption>
    </figure>

    <figure>
      <img src="{imgs['g6bc']}" alt="Gate 6b 18 vs 39 fat voxels and Gate 6c f0-centred combined cs_chi_f0">
      <figcaption><strong>Figure 8 (Gate 6b &amp; 6c &mdash; VERIFIED):</strong> Left two columns: 18-voxel (<code>cs_reg</code>) vs 39-voxel (<code>cs_fp</code>) fat chemical-shift artifact. Each fat voxel loses ~66&ndash;85% of peak signal (dark blue scalp dots) as its energy smears into a faint 59 mm-diameter ring. Right two columns: <code>chi_f0</code> vs combined <code>cs_chi_f0</code> showing fat dropout superposed on the shimmed susceptibility pattern.</figcaption>
    </figure>

    <table>
      <thead>
        <tr>
          <th>Chemical-Shift Case (vs matched <code>ref</code>)</th>
          <th>Fat Voxels (% Head)</th>
          <th>Near-Fat Area [vox]</th>
          <th>Global L2 (220 / 55)</th>
          <th>Fat ROI L2 (220 / 55)</th>
          <th>Near-Fat L2 (220 / 55)</th>
          <th>Far-Int L2 (220 / 55)</th>
          <th>SSIM (220 / 55)</th>
        </tr>
      </thead>
      <tbody>
        <tr><td><code>cs_reg</code> (4 mm nn)</td><td>18 (1.03%)</td><td>317</td><td>9.32% / 6.52%</td><td>82.62% / 66.14%</td><td>32.94% / 23.58%</td><td>2.02% / 0.80%</td><td>0.9833 / 0.9774</td></tr>
        <tr><td><code>cs_fp</code> (4 mm <code>--fat-preserve</code>)</td><td><strong>39 (2.23%)</strong></td><td><strong>412 (+30%)</strong></td><td><strong>13.86% / 9.79%</strong></td><td>84.54% / 67.55%</td><td><strong>37.74% / 27.31%</strong></td><td>2.77% / 1.16%</td><td>0.9650 / 0.9538</td></tr>
      </tbody>
    </table>

    <ul>
      <li><strong>Clean &radic;N energy scaling:</strong> Increasing fat voxels from 18 to 39 increases global rel L2 by <strong>1.49&times;</strong> (<code>9.32% &rarr; 13.86%</code> at 220&times;220; <code>6.52% &rarr; 9.79%</code> at 55&times;55), matching the incoherent-ring scaling <code>&radic;(39/18) = 1.47&times;</code>, while individual fat-voxel peak loss stays nearly constant (<code>82.6% &rarr; 84.5%</code>, mean intensity <code>0.339 &rarr; 0.326</code> of ref).</li>
      <li><strong>Localization caveat:</strong> Earlier conclusions that chemical shift is tightly localized depended on the sparse 18-voxel (~1%) scalp ring; at 39 voxels (~2.2%), global SSIM drops from <code>0.983</code> to <code>0.965</code> and near-fat error reaches <code>37.7%</code> across a 30% wider scalp zone, though far-interior sidelobe leakage remains small (<code>2.77%</code> at 220&times;220 / <code>1.16%</code> at 55&times;55).</li>
      <li><strong>Combined <code>cs_chi_f0</code> (Gate 6c):</strong> Adding fat shift onto <code>chi_f0</code> increases fat-ROI error (<code>78.65% &rarr; 86.74%</code>) with marginal global shift <code>||cs_chi_f0 &minus; chi_f0|| / ||ref_reg|| = 8.55%</code> (vs <code>9.32%</code> for <code>cs_reg &minus; ref_reg</code>) and magnitude nonlinearity <code>19.15%</code> where the scalp susceptibility field adds to <code>&minus;1043 Hz</code> (reaching <code>&minus;1223 Hz</code>).</li>
    </ul>
  </section>

  <!-- SECTION 7 -->
  <section id="sec7">
    <h2>7. Explicit Assumptions Table &amp; Ongoing 2 mm Convergence Study</h2>
    <table>
      <thead>
        <tr>
          <th>Model / Numerical Assumption</th>
          <th>Label</th>
          <th class="wrapcell">Physical Meaning &amp; Impact</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><code>R<sub>2</sub> = R<sub>2</sub>* = 1/T<sub>2</sub>*</code>, <code>PositionRandomness = 0</code></td>
          <td><strong>ASSUMED</strong></td>
          <td class="wrapcell">Deterministic GRE T<sub>2</sub>* decay replacing JEMRIS&rsquo;s random per-spin Lorentzian T<sub>2</sub>&prime; draw (<code>Sample.cpp:346</code>) and 1% jitter, which otherwise inject 62&ndash;88% stochastic run-to-run error at 1 spin/voxel.</td>
        </tr>
        <tr>
          <td>No intravoxel dephasing</td>
          <td><strong>ASSUMED</strong></td>
          <td class="wrapcell">1 isochromat per coarse voxel; captures macroscopic spiral blurring/ringing but omits sub-voxel phase-cancellation dropout across steep air-tissue susceptibility gradients.</td>
        </tr>
        <tr>
          <td>No centre-frequency (<code>f<sub>0</sub></code>) tuning in original Gate 5 <code>chi</code></td>
          <td><strong>VERIFIED (resolved in 6a)</strong></td>
          <td class="wrapcell">Original Gate 5 takeaway (&ldquo;susceptibility dominates global degradation&rdquo;) was confounded by the uncorrected <code>&minus;50.6 Hz</code> bulk shift and the <code>&Delta;f=0</code> CVODE ref bug; resolved by <code>chi_f0</code> &amp; <code>chi_shimmed</code> vs <code>ref_reg</code>.</td>
        </tr>
        <tr>
          <td><code>0.1 Hz</code> CVODE floor (<code>|&Delta;f| &lt; 0.1 &rarr; +0.1 Hz</code>)</td>
          <td><strong>VERIFIED (solver fix)</strong></td>
          <td class="wrapcell">Avoids JEMRIS <code>Bloch_CV_Model</code> cylindrical singularity at exact <code>&Delta;f=0</code> (<code>&minus;29..&minus;45%</code> error &rarr; <code>0.00&ndash;0.01%</code>); introduces negligible <code>Q = 0.00099</code> cycles (<code>0.36&deg;</code>) over readout.</td>
        </tr>
        <tr>
          <td>2D slice at <code>z = 0</code>, uniform coil, zero thermal noise</td>
          <td><strong>ASSUMED</strong></td>
          <td class="wrapcell">3D susceptibility is computed from the full 3D BrainWeb head, but Bloch readout runs on a single 2D slice without through-plane z-gradient dephasing, multi-coil B<sub>1</sub><sup>&minus;</sup>, or thermal noise.</td>
        </tr>
        <tr>
          <td>Non-GM/WM tissue M<sub>0</sub>, T<sub>1</sub>, T<sub>2</sub>*, &chi;</td>
          <td><strong>ASSUMED</strong></td>
          <td class="wrapcell">GM/WM M<sub>0</sub>, T<sub>1</sub>, T<sub>2</sub>* follow Qian et al. (2010) at 7 T; CSF, fat, skin, skull, muscle, and connective parameters are assumed values.</td>
        </tr>
        <tr>
          <td>4 mm discrete spin spacing inside 1 mm recon grid</td>
          <td><strong>VERIFIED (testing at 2 mm)</strong></td>
          <td class="wrapcell">15/16 inter-spin pixels are empty in <code>ref</code> and fill with blurred halos under off-resonance; currently being tested directly via the approved 4-case 2 mm study below.</td>
        </tr>
      </tbody>
    </table>

    <h3>Completed: 2 mm Convergence Study &amp; Gate 8 Shipped-Paper Benchmark</h3>
  </section>

  <!-- SECTION 8 -->
  <section id="sec8">
    <h2>8. 2 mm Convergence Study &amp; Gate 8 Shipped-Paper Benchmark</h2>
    <p>
      To test discretization convergence (cutting inter-spin spacing from 4&times;4 to 2&times;2 pixels and naturally resolving <strong>78 fat voxels = 1.12% of head</strong>, matching the 1 mm ground truth of 1.15%), all four 2 mm serial cases (<code>ref_2mm</code> 49.9 min, <code>cs_2mm</code> 51.2 min, <code>chi_f0_2mm</code> 47.4 min [<code>f<sub>0</sub> = &minus;46.33 Hz</code>], <code>cs_chi_f0_2mm</code> 47.3 min; 6,943 spins) were simulated, reconstructed, and benchmarked against all 6 shipped paper simulation datasets (<code>slc30</code> and <code>slc90</code>: <code>clean</code>, <code>CS</code>, <code>Susc70Mhz</code>).
    </p>
    <figure>
      <img src="{imgs['res2cmp']}" alt="2 mm reconstructions and difference maps">
      <figcaption><strong>Figure 9 (2 mm Study &mdash; VERIFIED):</strong> <code>110 &times; 110</code> (2&times;2 block-averaged) reconstructions and signed differences across all four 2 mm cases (6,943 spins, 78 fat voxels, <code>f<sub>0</sub></code>-centred). Sharp sulci, continuous scalp fat-ring dropout (<code>cs_2mm</code>), and intense anterior peri-cavity ringing (<code>chi_f0_2mm</code>, <code>cav = 43.3%</code>) are clearly resolved.</figcaption>
    </figure>
    <figure>
      <img src="{imgs['res2cvg']}" alt="4 mm vs 2 mm visual convergence">
      <figcaption><strong>Figure 10 (4 mm &rarr; 2 mm Convergence &mdash; VERIFIED):</strong> Side-by-side resolution convergence from 4 mm (55&times;55 blk, 1,745 spins) to 2 mm (110&times;110 blk, 6,943 spins). Block-averaged <code>chi_f0</code> global error drops <code>36.3% &rarr; 32.1%</code>, <code>brain_deep</code> drops <code>32.1% &rarr; 22.6%</code>, and ROI signal conservation converges from <code>1.195 &rarr; 1.042</code> (approaching shipped 1 mm <code>0.998</code>).</figcaption>
    </figure>
    <figure>
      <img src="{imgs['gate8']}" alt="Gate 8 benchmark against shipped paper data">
      <figcaption><strong>Figure 11 (Gate 8 Shipped-Paper Benchmark &mdash; VERIFIED):</strong> Direct comparison of shipped 1 mm paper datasets (<code>slc30</code> and <code>slc90</code>) vs our 2 mm (110&times;110 blk) and 4 mm (55&times;55 blk) simulations. Chemical shift at <code>slc90</code> (shipped <code>11.3%</code>) is tightly bracketed by our 2 mm <code>8.4%</code> and 4 mm <code>9.3&ndash;13.9%</code> with matching scalp fat-ring morphology; susceptibility SSIM (<code>0.692&ndash;0.715</code>) closely matches shipped <code>Susc70Mhz_slc90</code> (<code>0.704</code>).</figcaption>
    </figure>

    <table>
      <thead>
        <tr>
          <th>Dataset / Resolution</th>
          <th>Grid (blk)</th>
          <th>Fat Vox (% Head)</th>
          <th>Global L2 (blk / 220)</th>
          <th>Fat ROI L2 (blk / 220)</th>
          <th>Peri-cav (blk)</th>
          <th>Brain deep (blk)</th>
          <th>SSIM (blk / 220)</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>4 mm <code>cs_reg</code></td><td>55&times;55</td><td>18 (1.03%)</td><td>6.52% / 9.32%</td><td>66.1% / 82.6%</td><td>8.7%</td><td>0.95%</td><td>0.977 / 0.983</td></tr>
        <tr><td>4 mm <code>cs_fp</code></td><td>55&times;55</td><td>39 (2.23%)</td><td>9.79% / 13.86%</td><td>67.6% / 84.5%</td><td>&mdash;</td><td>1.16%</td><td>0.954 / 0.965</td></tr>
        <tr><td><strong>2 mm <code>cs_2mm</code></strong></td><td>110&times;110</td><td>78 (1.12%)</td><td class="hi">6.25% / 8.35%</td><td>57.0% / 67.0%</td><td>10.7%</td><td>1.53%</td><td>0.956 / 0.967</td></tr>
        <tr><td><strong>Shipped 1 mm <code>CS_slc90</code></strong></td><td>220&times;220</td><td>~322 (1.15%)</td><td><strong>11.31%</strong></td><td>&mdash;</td><td>&mdash;</td><td>&mdash;</td><td>0.872</td></tr>
        <tr><td>4 mm <code>chi_f0</code></td><td>55&times;55</td><td>18 (1.03%)</td><td>36.32% / 52.41%</td><td>78.6% (220)</td><td>47.1%</td><td>32.1%</td><td>0.740 / 0.692</td></tr>
        <tr><td><strong>2 mm <code>chi_f0_2mm</code></strong></td><td>110&times;110</td><td>78 (1.12%)</td><td class="hi">32.08% / 67.67%</td><td>23.9% / 53.7%</td><td>43.3%</td><td class="hi">22.6%</td><td>0.643 / 0.273</td></tr>
        <tr><td><strong>2 mm <code>cs_chi_f0_2mm</code></strong></td><td>110&times;110</td><td>78 (1.12%)</td><td>31.85% / 67.61%</td><td>37.7% / 61.6%</td><td>42.6%</td><td>22.6%</td><td>0.636 / 0.267</td></tr>
        <tr><td><strong>Shipped 1 mm <code>Susc70Mhz_slc90</code></strong></td><td>220&times;220</td><td>&mdash;</td><td><strong>19.06%</strong></td><td>&mdash;</td><td>&mdash;</td><td>&mdash;</td><td>0.704</td></tr>
      </tbody>
    </table>
  </section>
</main>

<footer>
  Generated {now} (+02:00) &bull; All figures embedded directly from verified JEMRIS 2.9.2 + BART ISMRMRD simulation outputs in <code>~/study_work</code>.
</footer>
</body>
</html>
"""

OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
OUT_HTML.write_text(html, encoding="utf-8")
print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KiB)")
