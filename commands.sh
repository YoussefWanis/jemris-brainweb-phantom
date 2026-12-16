#!/usr/bin/env bash
# Replay script of verified commands for the 7 T spiral-out GRE simulation study
set -euo pipefail

# Gate 0: Recon server smoke test
cd /home/wanis/python-ismrmrd-reco && ./send_data jemris example_data/simu/signals_spiralout_clean_slc30.h5 /home/wanis/study_work/logs/gate0_agent_test.h5

# Gate 1: Inspect and standardize BrainWeb label orientation
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate1_inspect.py
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate1_save_std.py

# Gate 2: Dipole sphere physics test and 4 mm phantom verification
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate2_test.py

# Gate 3: Single-spin unit and sign test
/home/wanis/study_work/.venv/bin/python /home/wanis/study_work/unit_test.py --v 314.1592653589793 --out /home/wanis/study_work/unit_test_run_exact
/home/wanis/study_work/.venv/bin/python /home/wanis/study_work/unit_test.py --v -314.1592653589793 --out /home/wanis/study_work/unit_test_run_neg

# Gate 4: Clean serial reference run, reconstruction, and orientation verification
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/real_phantom.py --labels /home/wanis/study_work/data/labels_std.npy --name ref --res 4 --slice 90 --b0 7.0 --fat-ppm 0.0 --cavity --out /home/wanis/study_work/study_v2/res4_slc90
cd /home/wanis/study_work/study_v2/res4_slc90/ref && nohup jemris simu.xml > /home/wanis/study_work/logs/gate4_ref_run2.log 2>&1
cd /home/wanis/python-ismrmrd-reco && ./send_data jemris /home/wanis/study_work/study_v2/res4_slc90/ref/signals_ismrmrd.h5 /home/wanis/study_work/study_v2/res4_slc90/ref/recon.h5
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate4_orient.py /home/wanis/study_work/study_v2/res4_slc90/ref

# Gate 5: Deterministic 4 mm 4-case comparison (ref, cs, chi, cs_chi) — serial nohup jemris, one at a time
for spec in \
  "ref:" \
  "cs:--fat-ppm 3.5" \
  "chi:--chi" \
  "cs_chi:--chi --fat-ppm 3.5"; do
  name="${spec%%:*}"
  flags="${spec#*:}"
  MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/real_phantom.py \
    --labels /home/wanis/study_work/data/labels_std.npy --name "$name" --res 4 --slice 90 --b0 7.0 \
    --cavity --deterministic $flags --out /home/wanis/study_work/study_v2/res4_det_nn
  (cd "/home/wanis/study_work/study_v2/res4_det_nn/$name" && nohup jemris simu.xml > "/home/wanis/study_work/logs/gate5_det_nn_${name}.log" 2>&1)
  (cd /home/wanis/python-ismrmrd-reco && ./send_data jemris "/home/wanis/study_work/study_v2/res4_det_nn/$name/signals_ismrmrd.h5" "/home/wanis/study_work/study_v2/res4_det_nn/$name/recon.h5")
done
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate5_analyze.py

# Gate 7: Single-spin PSF experiment (centre & +60 mm, 0(0.1)..1043 Hz)
/home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate7_psf_sim.py
cd /home/wanis/python-ismrmrd-reco && for pos in center off60; do for tag in df0p1 df50 df100 df132 df200 df300 df600 df1043; do ./send_data jemris "/home/wanis/study_work/study_v2/gate7_psf/${pos}_${tag}/signals_ismrmrd.h5" "/home/wanis/study_work/study_v2/gate7_psf/${pos}_${tag}/recon.h5"; done; done
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate7_psf_analyze.py

# Gate 6 (reduced, 4 mm): f0-centred & linear-shimmed chi, 39-voxel fat-preserve cs, and f0-centred cs_chi
OUT6=/home/wanis/study_work/study_v2/gate6_res4
for spec in \
  "ref_reg:" \
  "chi_f0:--chi --shim f0" \
  "chi_shimmed:--chi --shim linear" \
  "cs_reg:--fat-ppm 3.5" \
  "ref_fp:--fat-preserve" \
  "cs_fp:--fat-ppm 3.5 --fat-preserve" \
  "cs_chi_f0:--chi --fat-ppm 3.5 --shim f0"; do
  name="${spec%%:*}"
  flags="${spec#*:}"
  MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/real_phantom.py \
    --labels /home/wanis/study_work/data/labels_std.npy --name "$name" --res 4 --slice 90 --b0 7.0 \
    --cavity --deterministic $flags --out "$OUT6"
  (cd "$OUT6/$name" && nohup jemris simu.xml > "/home/wanis/study_work/logs/gate6_${name}.log" 2>&1)
  (cd /home/wanis/python-ismrmrd-reco && ./send_data jemris "$OUT6/$name/signals_ismrmrd.h5" "$OUT6/$name/recon.h5")
done
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate6_analyze.py

# Gate 8: Benchmark against shipped paper simulation datasets (slc30 & slc90)
mkdir -p /home/wanis/study_work/study_v2/gate8_shipped
cd /home/wanis/python-ismrmrd-reco && for sl in 30 90; do for c in clean CS Susc70Mhz; do ./send_data jemris "example_data/simu/signals_spiralout_${c}_slc${sl}.h5" "/home/wanis/study_work/study_v2/gate8_shipped/${c}_slc${sl}.h5"; done; done
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate8_benchmark.py

# 2 mm Convergence Study (6,943 spins, 78 fat voxels, serial nohup jemris)
OUT2=/home/wanis/study_work/study_v2/res2_slc90
for spec in \
  "ref_2mm:" \
  "cs_2mm:--fat-ppm 3.5" \
  "chi_f0_2mm:--chi --shim f0" \
  "cs_chi_f0_2mm:--chi --fat-ppm 3.5 --shim f0"; do
  name="${spec%%:*}"
  flags="${spec#*:}"
  MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/real_phantom.py \
    --labels /home/wanis/study_work/data/labels_std.npy --name "$name" --res 2 --slice 90 --b0 7.0 \
    --cavity --deterministic $flags --out "$OUT2"
  (cd "$OUT2/$name" && nohup jemris simu.xml > "/home/wanis/study_work/logs/res2_${name}.log" 2>&1)
  (cd /home/wanis/python-ismrmrd-reco && ./send_data jemris "$OUT2/$name/signals_ismrmrd.h5" "$OUT2/$name/recon.h5")
done
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/res2_analyze.py
MPLCONFIGDIR=/tmp/mpl /home/wanis/study_work/.venv/bin/python /home/wanis/study_work/gate8_benchmark.py
/home/wanis/study_work/.venv/bin/python /home/wanis/study_work/build_html_report.py
/home/wanis/study_work/.venv/bin/python /home/wanis/study_work/build_react_presentation.py
