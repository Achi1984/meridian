"""Diagnostic at unchanged fractional model quantities. Not an exchange order."""
from timeline import run
from audit import root,read,eq,check,D,json,sys
from levels import replay
def evaluate():
    rates={int(x['fundingTime']):D(x['realizedRate']) for x in read('fund40/ALGO-rates.json') if x['instId']=='ALGO-USDT-SWAP'}
    marks={x['t']:D(x['row'][1]) for x in read('fund40/marks.json') if x['symbol']=='ALGO' and x['kind']=='mark' and x['row'][-1]=='1'}
    index=read('raw165/books/index.json')
    out=[]
    for row in run():
        h=row['minutes']
        if h==240:continue
        acct='v12-algo-'+('paper' if h==60 else str(h))
        paths=list(root.glob('raw80/'+acct+'/*.json'))+list(root.glob('raw130/'+acct+'/*.json'))
        if h==120:paths.append(root/'raw155/52287564082-1.json')
        x,=[x for f in paths for x in read(f) if x['action']=='exit' and x['at']==row['entry_ms']]
        header=dict(minutes=h,n=row['n'],paper=x['net'],execution_verified=False)
        if str(row['entry_log']) not in index or str(row['exit_log']) not in index:
            check(row['entry_ms']>=1798416000000,'unexpected gap')
            out.append(dict(header,diagnostic=None))
            continue
        lots=x['qty']/10
        a=replay(('ALGO',row['entry_log'],1,lots))
        b=replay(('ALGO',row['exit_log'],-1,lots))
        f=sum((rates[t]*marks[t]*x['qty'] for t in range((a['book']//28800000+1)*28800000,b['book']+1,28800000)),D(0))
        out.append(dict(header,lots=lots,entry_with_fee=a['with_fee'],fees=a['fee']+b['fee'],funding=f,
                        diagnostic=b['nominal']-b['fee']-a['with_fee']-f))
    return out
if __name__=='__main__':print(json.dumps(evaluate(),default=str,indent=2))
