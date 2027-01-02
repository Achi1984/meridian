#!/bin/bash
set -eu
mkdir -p cache
cd cache
download() {
  local name="BTCUSDT-1m-$1.zip" kind=monthly
  if [[ ${#1} == 10 ]]; then kind=daily; fi
  local base="https://data.binance.vision/data/spot/$kind/klines/BTCUSDT/1m/$name"
  for suffix in .CHECKSUM ''; do
    if curl --max-time 45 -fsS "$base$suffix" -o "$name$suffix.tmp"; then mv "$name$suffix.tmp" "$name$suffix"; else echo "fehlend $name$suffix" >&2; fi
  done
}
export -f download
printf '%s\n' {2022..2025}-{01..12} 2026-{01..11} 2026-12-{01..31} 2027-01-01 2023-03-24 | xargs -P 6 -n 1 bash -c 'download "$1"' _
