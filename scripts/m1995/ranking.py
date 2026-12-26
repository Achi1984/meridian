"""Append ALGO as its own cohort to a NEW semicolon export only."""
import csv,datetime as dt
from zoneinfo import ZoneInfo
from capture import guard,NAMES
GROUP='ALGO M19 · Paper'
def stamp(t):return dt.datetime.fromtimestamp(t/1000,ZoneInfo('Europe/Vienna')).strftime('%d.%m.%Y %H:%M')
def fmt(x):return '' if x is None else ('%.6f'%x).replace('.',',')
def export(base,target,state,result):
    guard(state['last'])
    with open(base,encoding='utf-8-sig',newline='') as f:
        header,*rows=csv.reader(f,delimiter=';')
    if len(header)!=20 or header[:3]!=['Gruppe','Rang','Konto'] or any(len(r)!=20 for r in rows):
        raise ValueError('ranking schema')
    if any(r[0]==GROUP for r in rows):raise ValueError('duplicate cohort')
    with open(target,'x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerows([header]+rows)
        for n in NAMES:
            a=result['accounts'][n];net=a['cash']-1000
            mark=a['last_mark']
            note='Rang nach gemeinsam geschlossenen Signalen (%d). Realisiert nach Kosten. 2× Gebühren bei gleichen Fills. Offener Schätzwert ohne Funding und Tiefe.'%result['paired']
            writer.writerow([GROUP,a['rank'],n,stamp(state['started']),stamp(state['last']),'USDT',1000,
                fmt(net),fmt(net/10),'','',len(a['costs']),'',int(a['open']),fmt(mark[1] if mark else None),
                fmt(a['fees']),fmt(a['funding']),fmt(net-a['fees']),note,
                'https://br-restless-bread-bhnctsrk-algostatus.compute.c-10.eu-central-1.aws.neon.tech/'])
