#!/bin/bash
############## Raspberry Pi installation ###############
#
# Installs everything the blackjack game needs on a fresh Raspberry Pi OS
# (64-bit, with desktop). Run it in the project folder:
#
#   bash pi_setup.sh
#
# It can be run again safely: finished steps are skipped or go quickly.
# Lessons built in:
#   - /tmp lives in RAM on the Pi and is too small for torch: use the SD card
#   - the normal torch for ARM pulls in gigabytes of NVIDIA/CUDA packages:
#     install the CPU-only torch instead
#   - slow or unstable internet: long timeout, resume broken downloads
#

set -e
cd "$(dirname "$0")"
PROJECT="$(pwd)"

echo
echo "== 1/6  Systeempakketten (GPIO-knoppen, venv) =="
sudo apt update
sudo apt install -y python3-gpiozero python3-lgpio python3-venv unzip

echo
echo "== 2/6  Python-omgeving $PROJECT/.venv =="
if [ ! -d .venv ]; then
    # --system-site-packages: the venv can use gpiozero from Raspberry Pi OS
    python3 -m venv --system-site-packages .venv
fi
source .venv/bin/activate

mkdir -p "$HOME/pip-tmp"
export TMPDIR="$HOME/pip-tmp"
PIP="pip install --timeout 60"
if pip install --help | grep -q -- "--resume-retries"; then
    PIP="$PIP --resume-retries 20"
fi

echo
echo "== 3/6  torch, CPU-versie (grootste download, kan lang duren) =="
$PIP torch torchvision --index-url https://download.pytorch.org/whl/cpu

echo
echo "== 4/6  Overige pakketten =="
$PIP -r requirements-pi.txt

echo
echo "== 5/6  Model omzetten naar NCNN (sneller op de Pi) =="
if [ -d models/playing_cards_ncnn_model ]; then
    echo "Bestaat al: models/playing_cards_ncnn_model"
else
    yolo export model=models/playing_cards.pt format=ncnn imgsz=416
fi

echo
echo "== 6/6  Opruimen en controleren =="
pip cache purge || true
rm -rf "$HOME/pip-tmp"
python -c "import torch, cv2, ultralytics, gpiozero; print('torch', torch.__version__, '| opencv', cv2.__version__, '| ultralytics', ultralytics.__version__, '| gpiozero ok')"

echo
echo "Klaar. Starten met:"
echo "  cd $PROJECT && source .venv/bin/activate && DISPLAY=:0 python CardDetector.py"
