"""German M17 morning report, public market information only."""
from datetime import datetime
import online

LABELS = {'RANGING':'seitwärts', 'CALM':'ruhiger Trend', 'NERVOUS':'nervös',
          'FREE_FALL':'starker Rückgang', 'UNKNOWN':'unbestimmt'}


def fmt(x, digits=2):
    return f'{x:,.{digits}f}'.translate(str.maketrans(',.', '.,'))


def utc(iso):
    return datetime.fromisoformat(iso).strftime('%d.%m.%Y %H:%M')


def render(data):
    lines = ['## Meridian M17 · OKX Spot', '',
             f"Stundenschluss {utc(data['bars_1h_end'])} UTC · Vierstundenschluss {utc(data['bars_4h_end'])} UTC",
             '', '| Markt | Schluss in USDT | 24 h | Marktphase | Volumen 4h / Median |',
             '|---|---:|---:|---|---:|']
    for name in online.MARKETS:
        r = data['markets'][name]
        lines.append(f"| {name} | {fmt(r['close'])} | {fmt(100*r['trend_24h'])} % | "
                     f"{LABELS[r['phase']]} | {fmt(r['last_4h_volume_ratio'])}× |")
    hits = data['observations']
    recent = [r for r in hits if r['current']]
    lines.extend(['', f"**{len(recent)} aktuelle Treffer** bei zehn Regeln. "
                  f"{len(hits)} Treffer über die letzten sechs Vierstundenschlüsse."])
    for r in sorted(hits,key=lambda x:x['signal'], reverse=True):
        status = 'historisch verworfen' if r['historical_status']=='reject' else 'nur Forschung'
        lines.append(f"\n- {utc(r['signal'])} UTC · {r['version']} · {status}")
    lines.extend(['', 'Nur Beobachtung. Keine Handelsfreigabe.'])
    return '\n'.join(lines)


if __name__ == '__main__':
    print(render(online.collect()))
