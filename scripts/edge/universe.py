import csv,sys,glob,statistics
from datetime import date,timedelta
from collections import defaultdict
from select30 import EXCLUDED
def build(root):
    data=defaultdict(dict)
    for f in glob.glob(root+'/days?.csv'):
        with open(f) as stream:
            for row in csv.reader(stream):
                if row[1]=='missing': continue
                coin,d,o,_,q=row
                if coin.endswith('USDT') and coin[:-4] not in EXCLUDED:
                    data[coin][d]=float(q)
    with open('months.csv','w') as f:
        out=csv.writer(f,lineterminator='\n')
        for year in range(2022,2027):
            for m in (1,4,7,10):
                first=date(year,m,1)
                end=first-timedelta(days=1)
                dates=[str(end.replace(day=i)) for i in range(1,end.day)]
                rank=[]
                for c,d in data.items():
                    v=[d[x] for x in dates if x in d]
                    if len(v)>=20:rank.append((-sum(v),c))
                assert len(rank)>=100
                out.writerow([str(first)[:7]]+[c for _,c in sorted(rank)[:100]])
if __name__=='__main__':build(sys.argv[1])
