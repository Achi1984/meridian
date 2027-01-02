#!/usr/bin/env bash
# Independent raw archive pass. UTC day keys from exchange timestamps.
set -euo pipefail
export LC_ALL=C TZ=UTC
for z in "$1"/BTCUSDT-1m-202{4,5}-??.zip "$1"/BTCUSDT-1m-2026-??.zip "$1"/BTCUSDT-1m-2026-12-??.zip; do
    unzip -p "$z"
done | awk -F, '
function pnl(a,b,bp,  qty,proceeds) {
    qty=1000/a
    proceeds=qty*b
    return proceeds-1000-(1000+proceeds)*bp/10000
}
{
    stamp=$1/($1>1e14 ? 1000000 : 1000)
    if (stamp!=1704067200+60*(NR-1)) exit 2
    slot=strftime("%H%M",stamp)
    if (slot=="0000") { opening=$2+0; buy=0; sell=0 }
    if (slot+0<1200) {
        bought=int($10*1e8+0.5)
        buy+=bought
        sell+=int($6*1e8+0.5)-bought
        closing=$5+0
    }
    if (slot=="1201") { entry=$2; high=$3 }
    if (slot=="2359") {
        arm=(closing<=opening || sell==buy) ? "cash" : (sell>buy ? "NS03" : "control")
        printf "%s,%s,%.0f",strftime("%Y-%m-%d",stamp),arm,buy-sell
        if (arm!="cash") printf ",%.10f,%.10f,%.10f",pnl(entry,$2,11),pnl(entry,$2,33),pnl(high,$4,11)
        print ""
    }
}
END { if (NR!=1096*1440) exit 3 }
'
