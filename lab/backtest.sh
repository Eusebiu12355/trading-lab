#!/bin/bash
# Rulează toate testele etapei 3 pe perioada de construire. Rezultate: user_data/backtest_results/
# EUR: aug 2024 - dec 2025. USDT (rezistență): 2021 - iul 2024. Validarea 2026 rămâne neatinsă.
set -eu
cd "$(dirname "$0")/.."
run() {  # strategie tf set comision eticheta
  case $3 in
    eur)  stake=EUR;  range=20240801-20260101; pairs="BTC/EUR ETH/EUR" ;;
    usdt) stake=USDT; range=20210101-20240801; pairs="BTC/USDT ETH/USDT" ;;
    val)  stake=EUR;  range=20260101-20260701; pairs="BTC/EUR ETH/EUR" ;;  # validare, etapa 4
  esac
  name="$1-$2-$3-$5"; out="user_data/$RES/$name"; rm -rf "$out"; mkdir -p "$out"; chmod 777 "$out"
  printf '{"lab_trend_filter":%s,"stake_currency":"%s","lab_halts":false,"exchange":{"pair_whitelist":["%s","%s"]}}' \
    $FILTER $stake ${pairs% *} ${pairs#* } > "$out/override.json"
  detail=""; [ "$2" != 15m ] && detail="--timeframe-detail 15m"
  docker run --rm -e HTTPS_PROXY -v "$PWD/user_data:/freqtrade/user_data" $CLOUD_ARGS freqtradeorg/freqtrade:2026.11 \
    backtesting --config user_data/config.json --config "$out/override.json" $CLOUD_CFG \
    --strategy "$1" --timeframe "$2" $detail --timerange $range --fee "$4" --cache none --export trades \
    --datadir user_data/data/lucru --backtest-directory "$out" > "$out/run.log" 2>&1 || true
  ls "$out"/*.zip >/dev/null 2>&1 || echo "EROARE $name"
}
# TREND=1 pornește filtrul "stai" după media de 200 de zile
FILTER=false; RES=${OUT:-backtest_results}
[ -n "${TREND:-}" ] && { FILTER=true; RES=backtest_results_trend; }
CLOUD_ARGS=""; CLOUD_CFG=""
if [ -n "${CLOUD:-}" ]; then
  CLOUD_ARGS="--network host -e SSL_CERT_FILE=/ca.crt -e REQUESTS_CA_BUNDLE=/ca.crt -v /root/.ccr/ca-bundle.crt:/ca.crt:ro -v $PWD/cloud/config.json:/freqtrade/cloud.json:ro"
  CLOUD_CFG="--config /freqtrade/cloud.json"
fi
FEES=${FEES:-"0:fara 0.0025:baza 0.003:dublu"}
for s in ${STRATS:-TrendEMA RevenireRSI BreakoutDonchian}; do for tf in ${TFS:-15m 1h}; do for set in ${SETS:-eur usdt}; do
  for f in $FEES; do
    run $s $tf $set ${f%:*} ${f#*:} &
    while [ "$(jobs -rp | wc -l)" -ge 4 ]; do wait -n; done
  done
done; done; done
wait
echo gata
