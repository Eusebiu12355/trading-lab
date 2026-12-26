#!/bin/sh
# Descarcă istoricul de prețuri. Folosire: lab/descarca.sh 20240801- BTC/EUR ETH/EUR
# În cloud: CLOUD=1 lab/descarca.sh ...
set -eu
cd "$(dirname "$0")/.."
range=$1; shift
F="-f docker-compose.yml"; C=""
if [ -n "${CLOUD:-}" ]; then F="$F -f cloud/compose.yml"; C="--config /freqtrade/cloud.json"; fi
docker compose --project-directory . $F run --rm -T --no-deps --name "date-$$" freqtrade download-data \
  --config user_data/config.json $C --timeframes ${TF:-15m 1h} --timerange "$range" --pairs "$@"
