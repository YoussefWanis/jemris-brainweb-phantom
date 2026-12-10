# Running the engine from the web UI

`engine_ui.py` is a local web app that runs `real_phantom.py` from a form. It starts
the same commands you would type by hand, so every result and caveat in the main README
still applies. The UI adds job management, live logs and a gallery of finished cases.

## 1. Before you start

You need the same things as the command-line workflow:

1. A Python environment with the packages in `requirements.txt`.
2. The BrainWeb label file in `data/` (see the main README).
3. `jemris` on your PATH, for the Simulate step.
4. A running python-ismrmrd-server with the `bart_jemris` config on port 9002, for the
   Reconstruct step. The UI shows a green dot when it can reach that port.
5. The `REPO`, `SEQ` and `COIL` paths at the top of `real_phantom.py` edited for your machine.

`engine_ui.py` and `real_phantom.py` must sit in the same folder. The UI looks for the
label file relative to that folder.

## 2. Start the UI

    source .venv/bin/activate
    python engine_ui.py            # or: python engine_ui.py 8080

Open http://localhost:8000 in your browser (WSL users: the Windows browser works).
Leave the terminal running. Stop the UI with Ctrl+C.

The server listens on 127.0.0.1 only, has no login, and can start processes on your
machine. Do not expose it to a network.

## 3. The form

| Field | Meaning | Allowed values |
|---|---|---|
| Presets | Fill in name, fat shift, susceptibility and cavity for a standard case | ref, cs, chi, cs_chi, chi_cav |
| Case name | Folder name for this case's outputs | letters, digits, `_`, `-`, up to 40 characters |
| Label file | BrainWeb volume, relative to the UI's folder or an absolute path | must exist |
| Resolution | Phantom voxel size in mm | 1, 2, 4, 5, 10 (must divide the 220 mm FOV) |
| Slice | Axial slice index in the 1 mm volume | 0 to 180 |
| B0 (T) | Field strength | 0.1 to 20 |
| Fat shift (ppm) | Size of the fat offset, applied as a negative frequency | 0 to 10 (0 turns it off) |
| Susceptibility field | Adds the field computed from the 3D tissue geometry | on or off |
| Air cavity | Carves a sinus-like air pocket | on or off |

Presets do not change resolution, slice or B0. They only set the name, fat shift and the
two checkboxes. The cavity only changes the field when Susceptibility field is also on.

Invalid values show a red message under the buttons and nothing is started.

## 4. The four buttons

| Button | What it runs | Writes to `study_real/<name>/` |
|---|---|---|
| Build only | builds the phantom, no JEMRIS | `sample.h5`, `phantom.png`, `params.json` |
| Simulate | builds, then runs JEMRIS (slow) | the above plus `signals_ismrmrd.h5` and JEMRIS files |
| Reconstruct | builds, then sends the signal to the recon server | `recon.h5`, `img.npy`, `phase.npy`, `recon.png` |
| Simulate and reconstruct | both, in one job | everything |

Reconstruct needs `signals_ismrmrd.h5` from an earlier Simulate with the same settings.

**Keep the settings identical between Simulate and Reconstruct.** Every button rebuilds
`sample.h5` and `params.json` from the current form. If the form differs from the
simulation, `params.json` will describe the wrong case. The Load settings button in the
gallery copies a finished case's settings back into the form to avoid this.

## 5. Recommended first run

1. Click the `ref` preset and press **Build only**. Check `phantom.png` in the gallery:
   a head-shaped label map, zero signal in air, and an off-resonance panel of 0 Hz.
2. Press **Simulate and reconstruct** for `ref`. At 4 mm this takes about 14 minutes on
   one CPU core. The log shows JEMRIS progress.
3. When the job status says `done`, the gallery shows `recon.png` for `ref`.
4. Click the `cs`, `chi`, `cs_chi` and `chi_cav` presets in turn and start each one.
   They run in parallel, so start all four at once if you have the cores.
5. Press **Compare all against ref**. The UI writes `compare.png` and prints one
   relative-difference percentage per case.

## 6. Jobs and logs

Each started run appears in the Jobs panel with its action, status and elapsed time.
Click a job to see the end of its log. Statuses:

- `running`: in progress. The Stop button ends the whole process group.
- `done`: finished with exit code 0.
- `failed (n)`: exited with code n. Read the log for the cause.
- `stopped`: you pressed Stop.

Log files are kept in `logs/`, named like `003_cs_both.log`. Jobs keep running if you
close the browser tab or stop the UI, but a restarted UI forgets them. The log files stay.

Rough time estimates shown under the form are scaled from a 14 minute run at 4 mm, and
assume one core per job. Off-resonance cases can take longer.

## 7. The gallery

A case appears once its folder contains `sample.h5`. Each card shows the resolution,
grid size, spin count, off-resonance range in Hz, and the settings used. Two badges show
whether the case has been simulated and reconstructed, followed by `phantom.png` and
`recon.png`. Compare needs a reconstructed case named exactly `ref`.

## 8. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| Red dot, "Recon server not found" | Start the recon server. Simulate and Build do not need it. |
| Message "Label file not found" | Fix the path, or put the file in `data/`. |
| Message "Resolution must divide 220 mm" | Choose 1, 2, 4, 5 or 10. |
| Job `failed`, log mentions `jemris` | `jemris` is not on your PATH, or the `SEQ` and `COIL` paths in `real_phantom.py` are wrong. |
| Job `failed` during Reconstruct, log mentions `KeyError` | You are on an older `real_phantom.py`. Use the version that reads the timestamp-named image group. |
| Job `failed` during Reconstruct, no `signals_ismrmrd.h5` | Run Simulate first, with the same settings. |
| Page does not load | The port may be in use. Start with another port, for example `python engine_ui.py 8080`. |
| Windows browser cannot reach localhost | Try the WSL address from `hostname -I`, or run the UI from a Windows-side browser inside WSL. |

## 9. Limits to keep in mind

- The unit (rad/s) and sign convention for off-resonance are still unverified. Run a
  single-spin test before trusting the Chemical shift and Susceptibility results.
- The output folder is fixed at `~/study_work/study_real`, matching the script's default.
- One 2D axial slice per case. There is no multi-slice or 3D mode.
