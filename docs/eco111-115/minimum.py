"""Operational screens. Do not rank, annualize, or approve any account."""
from audit import run,read,need,near,D,csv
import sys
def screens():
    data=run()
    old=read('ind105.json')['closed_2026']
    for r in data['accounts']+[dict(bot='WLD-USDT-SWAP',capital=1000,closed=18,realized=read('raw115/wld.json')['accounts']['baseline']['net'])]:
        b=r['bot']
        row=old.get(b)
        need((row or {}).get('trades',0)==r['closed'],'count')
        if row:near(D(row['net']),r['realized'])
        stress=D(row['double_cost_net']) if row else None
        without=D(row['ex_top3']) if row and row['trades']>3 else None
        failures=[]
        if not row:failures.append('keine Abschlüsse')
        if stress is not None and stress<=0:failures.append('Kostenstress negativ oder null')
        if without is None:failures.append('zu wenige Abschlüsse für Top-3-Abzug')
        elif without<=0:failures.append('ohne Top 3 negativ oder null')
        if b in ('WLD-USDT-SWAP','v12-algo-240'):failures.append('zeitgerechter Einstieg unbelegt')
        failures.append('Vollkosten und unabhängiger Vorteil unbelegt')
        yield [b,r['capital'],r['closed'],r['realized'],stress,without,100*D(60)/r['capital'],100*D(660)/r['capital'],' / '.join(failures),'GESPERRT']
    for b,x in data['demo']['gold'].items():
        yield [b,None,1,x['gross'],None,None,None,None,'nur ein Einstieg / Finanzierung und tatsächliche Ausführung offen','GESPERRT']
    for b in ('V2','V3','V4','V5'):
        yield [b,1000,None,None,None,None,6,66,'aktueller Kontenabgleich fehlt','GESPERRT']
if __name__=='__main__':
    w=csv.writer(sys.stdout,delimiter=';',lineterminator='\n')
    w.writerow(['Konto','Start','Abschlüsse bzw Gold-Einstiege','Realisiert laut Modell','Doppelte Gebühren und Impact','Ohne beste 3','60 USD pro Jahr in Prozent','660 USD pro Jahr in Prozent','Offen','Status'])
    w.writerows(screens())
