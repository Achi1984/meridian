#!/bin/bash
# Independent raw row count, calendar difference and daily/monthly comparison.
set -euo pipefail
export LC_ALL=C
cd cache
day=BTCUSDT-1m-2023-03-24.zip
echo "305d0f6cdb8a6cfd8063a7d48c66f14b33727d934857746d549663e94b41312d  $day" | sha256sum -c -
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
unzip -p "$day" > "$tmp/day"
unzip -p BTCUSDT-1m-2023-03.zip | awk -F, '$1>=1679616000000 && $1<1679702400000' > "$tmp/month"
cmp "$tmp/day" "$tmp/month"
awk -F, 'BEGIN {t=1679616000000}
  {if ($1 != t) {if(t!=1679661600000 || $1!=1679666400000) exit 1; jumps++}
   if ($7-$1!=59999) {if ($1!=1679661540000) exit 1; partial++}
   if ($9==0) empty++
   t=$1+60000}
  END {if(NR!=1360 || jumps!=1 || partial!=1 || empty!=72 || t!=1679702400000) exit 1}' "$tmp/day"
for period in {2022..2025}-{01..12} 2026-{01..11} 2026-12-{01..31} 2027-01-01; do
    unzip -p "BTCUSDT-1m-$period.zip"
done | awk -F, '{
  sec=$1/(length($1)==13 ? 1000 : 1000000)
  if(sec>1798761600) next
  if(n && sec-last!=60) {if(sec-last!=4860 || sec!=1679666400) exit 1; jumps++}
  last=sec; n++
} END {if(n!=(1798761600-1640995200)/60+1-80 || jumps!=1 || last!=1798761600) exit 1
       print n, "distinct times, one gap"}'
