# Fix Log (`FIXLOG.md`)

Every failure or discrepancy encountered during the study is recorded here following the Fix-Verify-Record protocol:
- **Symptom & Hypothesis**
- **Root Cause**
- **Change Made**
- **Verification Evidence (command + independent check)**

---

## 2026-12-16 14:28 (+02:00) — WSL Crash During `pjemris`/`mpirun` Test (Cause Unconfirmed)

- **Symptom & Hypothesis**: During Gate 4, while testing `pjemris` under `mpirun` (at `logs/pjemris_test`) concurrently with the Gate 4 reference `jemris` simulation (`study_v2/res4_slc90/ref`), the WSL VM crashed with `Wsl/Service/E_UNEXPECTED`, terminating the previous session. Probable cause is memory exhaustion from concurrent MPI/JEMRIS processes under the WSL memory limit (~7.6 GiB RAM at the time), though the exact root cause is **UNCONFIRMED** (no kernel/WSL crash dump inspected).
- **Root Cause**: Unconfirmed; suspected WSL memory exhaustion or MPI/OpenMPI interaction under WSL while running `pjemris`/`mpirun` alongside an active serial `jemris` job.
- **Change Made**:
  1. Permanently disabled use of `pjemris` and `mpirun` for all remaining gates.
  2. Switched strictly to serial `jemris` execution (`nohup jemris simu.xml`), running only **one case at a time**.
  3. Added mandatory `free -m` memory checks before and during every long `jemris` job (stop condition if free memory drops below ~1 GB).
  4. Marked the interrupted Gate 4 reference run (`study_v2/res4_slc90/ref`, which reached only 9% before the crash) as unfinished for a clean rerun.
- **Verification Evidence**:
  - Post-recovery environment check (`free -m` at 14:40): 9,946 MiB total RAM, 4,557 MiB free, 8,565 MiB available, 8,192 MiB swap.
  - Recon server re-verified on `localhost:9002`: `cd /home/wanis/python-ismrmrd-reco && ./send_data jemris example_data/simu/signals_spiralout_clean_slc30.h5 /home/wanis/study_work/logs/gate0_reverify.h5` -> exit code 0 (`Sent 16 acquisitions | Received 4 images`).
  - Gate 4 reference run will be rerun cleanly from scratch with serial `jemris` and verified before proceeding.

## 2026-12-16 15:04 (+02:00) — JEMRIS Per-Spin Stochastic `R2'` Cauchy Noise & Position Jitter Swamping `case - ref` Comparisons

- **Symptom & Hypothesis**:
  1. Visual inspection of the Gate 4 reference reconstruction (`logs/gate4_orient_smooth.png`) revealed ~15 random dark/blurred holes scattered across the brain even though `DB = 0` everywhere.
  2. Inspection of prior `study_real` runs (`study_real/compare.png`) showed `cs - ref` had **35.02%** global relative L2 difference — and **33.94%** relative L2 difference in the **far-from-fat brain interior** (where `DB = 0` in both `ref` and `cs`), almost as large as the near-fat region (45.34%).
  - Hypothesis: JEMRIS's internal RNG (`m_rng`) is re-seeded per run and injects random per-spin perturbations that dominate `case - ref` at 1 spin/voxel.
- **Root Cause (VERIFIED in `/home/wanis/jemris/src`)**:
  1. `Sample.h:424`: `m_rng = RNG( val * (long ) clock() );` seeds every run differently from wall/CPU clock.
  2. `Sample.cpp:51, 332-334`: default `m_pos_rand_perc = 1.0` adds Gaussian position jitter (`sigma = 1% * res = 0.04 mm` at 4 mm) to every spin.
  3. `Sample.cpp:342-346`: whenever `R2S > R2` in `sample.h5`, JEMRIS adds a **random Cauchy/Lorentzian frequency offset** `tan(PI * (m_rng.uniform() - 0.5)) * (R2S - R2)` to every spin, while `Bloch_CV_Model.cpp:58` only applies `R2` for transverse relaxation. With 1 spin per voxel, there is no sub-voxel ensemble averaging: each spin gets a heavy-tailed random frequency kick (different every run), producing random dark holes in `ref` and a ~34% stochastic noise floor between any two runs.
- **Change Made**:
  - Added `--deterministic` option to `/home/wanis/study_work/real_phantom.py`:
    1. Sets `R2 = R2S = 1 / T2*` in `sample.h5` (exact deterministic GRE $e^{-t/T_2^*}$ transverse decay for a single isochromat per voxel, with `R2' = R2S - R2 = 0` so no unaveraged Cauchy kick is drawn).
    2. Adds `PositionRandomness="0"` to `<parameter .../>` in `simu.xml` (`Simulator.cpp:191-192`).
  - Also added optional `--fat-preserve` flag (for Constraint 4 if needed): marks a coarse voxel as fat (`label 4`) whenever its `res x res` 2D block in the 1 mm slice has fat fraction `>= 0.25`.
- **Verification Evidence**:
  - 10-spin GM repeatability test (`logs/rng_check`, identical inputs run twice with `jemris`, k-space relative L2 `||S2 - S1|| / ||S1||`):
    - Default (`R2=1/50, R2S=1/24.2`, `PR=1%`): **87.917311%** (`|s1| = 10.9471`)
    - `PositionRandomness="0"` only (`R2!=R2S`): **61.981007%** (`|s1| = 11.0207`)
    - Deterministic GRE (`R2=R2S=1/24.2`, `PR=0`): **0.000000%** (`|s1| = 6.3170`, reflecting true $T_2^*$ decay)
  - Full-brain verification will be checked in Gate 5 by verifying far-from-fat interior `||cs - ref|| / ||ref||` drops from 33.94% to near zero (pure PSF sidelobe leakage from the shifted fat ring).

## 2026-12-16 16:20 (+02:00) — JEMRIS `Bloch_CV_Model` Cylindrical-Coordinate Singularity at Exact `df = 0.0 Hz`

- **Symptom & Hypothesis**:
  1. In Gate 7 PSF shift-invariance checks, `off60_df0` had a 10.2% lower peak than `center_df0` (`11.87` vs `13.21`, patch rel L2 `20.4%`), and `off60_df50` had a *higher* peak than `off60_df0` (`peak_rel = 1.076 > 1.0`), whereas `center` and `off60` matched to `~1.1%` for all `df >= 50 Hz`.
  2. In Gate 5, `chi` had `mean_ratio = 1.59` (`||img||_2` +31% higher than `ref`) even though off-resonance blurring should not create +30–59% extra transverse magnetization.
  - Hypothesis: JEMRIS's CVODE Bloch solver mis-integrates the RF excitation pulse specifically when `df = 0.0 Hz`.
- **Root Cause (VERIFIED in `/home/wanis/jemris/src/Bloch_CV_Model.cpp:158-159`)**:
  - `Bloch_CV_Model` integrates in cylindrical coordinates `(AMPL, PHASE, ZC)` with `ydot[PHASE] = (c*My_dot - s*Mx_dot) / (Mxy > ATOL1 ? Mxy : ATOL1)`.
  - During `TR = 1000 ms`, tissues with `T2* = 3..24.2 ms` decay to `Mxy ~ 10^-18 << ATOL1`. When the next 2.5 ms SINC RF pulse arrives at exact `df = 0.0 Hz`, the solver hits the clamped `Mxy <= ATOL1` coordinate singularity and under-excites the spin wildly across interleaves (`Mxy` oscillating `0.0063..0.1336` at `df = 0.0 Hz`).
  - Any spin with `|df| >= 0.01 Hz` smoothly precesses off the coordinate singularity during excitation and matches the exact analytical Ernst equation (`M0 * (1-E1)/(1-cos(FA)*E1) * sin(FA) * exp(-TE/T2*)`).
- **Change Made**:
  - Added a numerical regularization floor `|df| < 0.1 Hz -> +0.1 Hz` (on spins with `M0 > 0`) in `--deterministic` mode in `/home/wanis/study_work/real_phantom.py` and in Gate 7 (`0 Hz` reference evaluated at `0.1 Hz`, where $Q = 0.1 \times 0.009878 = 0.00099$ cycles = $0.36^\circ$ over the entire readout -> zero physical blurring).
  - Re-run deterministic `ref` (and `cs`) with this `0.1 Hz` floor so Gate 6a/6b/6c (and corrected Gate 5 comparison against `chi` and `cs_chi`) use an uncorrupted Ernst-accurate reference baseline.
- **Verification Evidence (`logs/ernst_verify` & `logs/cvode_df0_test`, VERIFIED)**:
  - Single-spin `Mxy(TE=5 ms)` across 15 interleaves vs analytical Ernst equation (`TR=1000 ms, FA=10 deg`):
    - **CSF** (Ernst `0.16076`): `df=0.0 Hz` -> `0.14827` (`-7.77%`, CV `13.65%`) | `df=0.1 Hz` -> `0.16155` (`+0.49%`, CV `0.007%`)
    - **GM**  (Ernst `0.12121`): `df=0.0 Hz` -> `0.08570` (`-29.30%`, CV `20.44%`) | `df=0.1 Hz` -> `0.12122` (`+0.01%`, CV `0.001%`)
    - **WM**  (Ernst `0.10246`): `df=0.0 Hz` -> `0.06404` (`-37.49%`, CV `20.80%`) | `df=0.1 Hz` -> `0.10246` (`+0.00%`, CV `0.001%`)
    - **fat** (Ernst `0.12155`): `df=0.0 Hz` -> `0.08087` (`-33.46%`, CV `34.00%`) | `df=0.1 Hz` -> `0.12154` (`-0.00%`, CV `0.001%`)
    - **skin** (Ernst `0.09317`): `df=0.0 Hz` -> `0.05140` (`-44.84%`, CV `25.45%`) | `df=0.1 Hz` -> `0.09318` (`+0.01%`, CV `0.001%`)
  - Sweep on `M0=1, T1=2132, T2*=24.2` (Ernst `0.13775`): `df=0.0` (`0.09850`, CV `28.2%`), `df=1e-4` (`0.12306`, CV `7.9%`), `df=0.01` (`0.13783`, CV `0.03%`), `df=0.1` (`0.13775`, CV `0.001%`), `df=1.0` (`0.13775`, CV `0.001%`).
