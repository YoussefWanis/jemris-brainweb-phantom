# Chemical shift and susceptibility effects in 7 T spiral MRI (JEMRIS + BrainWeb)

> **Status: Gates 0–7 verified at 4 mm; 2 mm convergence study in progress.**
> Full physics report with embedded illustrations: [`report/physics_report.html`](report/physics_report.html).
> Verification journal and solver fix records: [`LOG.md`](LOG.md), [`FIXLOG.md`](FIXLOG.md), [`commands.sh`](commands.sh).


A simulation framework for studying how two off-resonance sources degrade spiral-out
gradient-echo images at 7 T: fat chemical shift and susceptibility-induced field
inhomogeneity. A realistic head phantom is built from the BrainWeb discrete anatomical
model, simulated with the JEMRIS Bloch simulator, and reconstructed with a
python-ismrmrd-server / BART pipeline. All images are simulated, not scanner data.

## Why this matters
Spiral trajectories sample k-space over a long readout, so any off-resonance
accumulates phase during the readout and shows up as blurring (and ring-like
artifacts), not as a clean spatial shift. Both effects scale with B0:

- 1 ppm at 7 T is about 298 Hz.
- Fat sits about 3.4 ppm below water, roughly 1 kHz at 7 T.
- Example: a 1 kHz offset over a 5 ms readout accumulates 5 full cycles of phase.

## The two effects

### 1. Fat chemical shift (`--fat-ppm`)
Voxels labelled fat (BrainWeb label 4) get a constant frequency offset of
`-fat_ppm * 42.577 MHz/T * B0`. The sign is negative because fat resonates below
water. Use 3.4 for the main aliphatic fat peak. The default is 0 (effect off).

### 2. Susceptibility-induced field (`--chi`)
Each tissue label is assigned a magnetic susceptibility (ppm, SI), and the resulting
field offset is computed from the full 3D geometry with the standard dipole model:

    dB/B0 = IFFT[ (1/3 - kz^2/k^2) * FFT(chi) ]

B0 is along the third array axis (z). The volume is zero-padded into a cube of air
to limit FFT wrap-around, then one axial slice is extracted. The field is strongest
at air-tissue interfaces.

`--cavity` carves an air ellipsoid behind the front of the head (a sinus-like
cavity) because BrainWeb has no air cavities of its own. It only changes the
field when combined with `--chi`.

## Experiment design
Four cases isolate each effect against a clean baseline:

| Case     | Flags                    | Purpose                          |
|----------|--------------------------|----------------------------------|
| `ref`    | (none)                   | no off-resonance, baseline       |
| `cs`     | `--fat-ppm 3.4`          | chemical shift only              |
| `chi`    | `--chi`                  | susceptibility only              |
| `cs_chi` | `--chi --fat-ppm 3.4`    | both (fields add linearly)       |

Add `--cavity` to the `chi` cases to study a strong local air-tissue field.

## Usage
    pip install -r requirements.txt
    python real_phantom.py --labels data/phantom_1.0mm_normal_crisp.mnc.gz \
        --name cs_chi --res 4 --slice 90 --chi --fat-ppm 3.4 --run --recon

Each case writes `sample.h5`, `phantom.png` (labels, M0, off-resonance map in Hz),
`params.json`, and, after `--recon`, `recon.png`, `img.npy` and `phase.npy`.
`--run` and `--recon` can be used separately, with identical flags.

Phantom resolution (`--res`) must divide the 220 mm FOV (1, 2, 4, 5, 10 mm).
At 4 mm the phantom is 55x55 with about 2000 spins, and one JEMRIS simulation took
about 14 minutes on a single CPU core. Cases are independent and can run in parallel.

The paths at the top of the script (REPO, SEQ, COIL) assume my local layout. Edit
them for yours. Reconstruction expects a running python-ismrmrd-server with a
`bart_jemris` config on localhost:9002.

## Data
The BrainWeb volume is not included. Download the "Discrete Model" (MINC) from
https://brainweb.bic.mni.mcgill.ca/anatomic_normal.html and place it in `data/`.
Please follow BrainWeb's citation requirements.

## Sequence parameters
TODO: spiral-out GRE details (readout duration, TE, TR, flip angle, FOV, matrix).

## Results
TODO: add reconstructed images for ref, cs, chi and cs_chi.

## Limitations and assumptions
- The off-resonance unit expected by JEMRIS (rad/s) is assumed, not yet verified.
  A single-spin unit/sign test should be run before trusting the results.
- The phantom is a single 2D axial slice. The field is computed in 3D, but
  through-slice intravoxel dephasing is represented only by R2*.
- Only GM/WM M0, T1 and T2* follow published 7 T values (Qian et al. 2010). All other
  tissue parameters and all susceptibility values are assumptions.
- Fat is given the same susceptibility as other soft tissue.
- Downsampling to coarse resolution is nearest-neighbour, which can alias the field map.
- The cavity geometry is a simple ellipsoid, not a real sinus.

## Local web UI
`engine_ui.py` is a small local web app (Python standard library plus numpy and
matplotlib) that runs `real_phantom.py` from a form instead of the command line.

    python engine_ui.py        # then open http://localhost:8000

- Preset buttons for `ref`, `cs`, `chi`, `cs_chi` and `chi_cav`, with editable
  resolution, slice, B0, fat shift, susceptibility and cavity options.
- Build only, simulate, reconstruct, or both. Several simulations can run in parallel.
- Live job log with a Stop button, and an indicator for the recon server on port 9002.
- A gallery of finished cases, and a "Compare all against ref" button that writes
  `compare.png` and prints each case's relative difference from `ref`.

It runs on your own machine and starts the same commands described above, so the
same assumptions and caveats apply. Logs are written to `logs/`.

A step-by-step guide to the UI, with the form fields, buttons, job states and
troubleshooting, is in [docs/USING_THE_UI.md](docs/USING_THE_UI.md).
