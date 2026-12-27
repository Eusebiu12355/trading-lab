#!/bin/sh
# Etapa 3d: trendul săptămânal pe BTC/USDT și ETH/USDT, 2018-2020. Datele: TF=1d, de la 20170101 (--prepend).
set -eu
cd "$(dirname "$0")/.."
OUT=user_data/backtest_results_saptamanal; rm -rf $OUT; mkdir -p $OUT; chmod 777 $OUT
echo '{"stake_currency":"USDT","lab_halts":false,"exchange":{"pair_whitelist":["BTC/USDT","ETH/USDT"]}}' > $OUT/override.json
A=""; C=""
if [ -n "${CLOUD:-}" ]; then
  A="--network host -e SSL_CERT_FILE=/ca.crt -e REQUESTS_CA_BUNDLE=/ca.crt -v /root/.ccr/ca-bundle.crt:/ca.crt:ro -v $PWD/cloud/config.json:/freqtrade/cloud.json:ro"
  C="--config /freqtrade/cloud.json"
fi
docker run --rm -e HTTPS_PROXY -v "$PWD/user_data:/freqtrade/user_data" $A freqtradeorg/freqtrade:2026.11 \
  backtesting --config user_data/config.json --config $OUT/override.json $C --strategy TrendSaptamanal \
  --timeframe 1d --timerange 20180101-20210101 --fee 0.0025 --cache none --export trades \
  --datadir user_data/data/lucru --backtest-directory $OUT > $OUT/run.log 2>&1
docker run --rm -i --network none -v "$PWD/user_data:/freqtrade/user_data:ro" \
  --entrypoint python freqtradeorg/freqtrade:2026.11 - < lab/raport_saptamanal.py
