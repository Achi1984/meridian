"""Cross-check raw daily events against Claude reference for each market."""
import sys
import channel190 as c
import ref190

def compare(root):
    digest=c.sha256()
    count=events=0
    for venue,start,stop in [('Binance',c.earlier.START,c.earlier.END),('OKX',c.START,c.STOP)]:
        for s in c.NAMES:
            bars,rates=c._early(root,s) if venue=='Binance' else c._okx(root,s,digest)
            h,l,cl,_=c.prepare(bars,rates,start,stop)
            for n,m in c.CHANNELS:
                reference=ref190.events(h,l,cl,n,m)
                if reference!=c.events(h,l,cl,n,m):
                    raise ValueError((venue,s,n,m))
                count+=1
                events+=len(reference)
    if digest.hexdigest()!=c.DIGEST:
        raise ValueError('input')
    print(count,events)

if __name__=='__main__':
    compare(c.Path(sys.argv[1]))
