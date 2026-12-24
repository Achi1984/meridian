"""M14.40: disabled comparison, only explicit offline fixture replay."""
import argparse
from trial40 import PAPER,run,write,Path

def rehearsal(root):
    data,_=run(root,paper=True)
    summary=[x for x in data if x['year']=='all']
    if tuple(x['rule'] for x in summary)!=PAPER or any(x['signals']!=871 for x in summary):
        raise ValueError('incomplete rehearsal')
    return [dict(mode='historical_only',enabled=False,start_usdt=5000,reserve_usdt=1000,**x)
            for x in summary]

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--replay',type=Path,required=True)
    args=parser.parse_args()
    write('rehearsal',rehearsal(args.replay))
