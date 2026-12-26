#!/bin/sh
# Rulează verificarea datelor în containerul Freqtrade (are pandas).
set -eu
cd "$(dirname "$0")/.."
docker run --rm --network none -v "$PWD/user_data:/freqtrade/user_data" -v "$PWD/lab:/lab:ro" \
  --entrypoint python freqtradeorg/freqtrade:2026.11 /lab/verifica_date.py
