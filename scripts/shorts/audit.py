from select30 import load, dates, DAY, rank, EXCLUDED
import csv


def holes(data):
    bounds = {c:(min(s),max(s)) for c,s in data.items()}
    for _,d in dates():
        cutoff = rank(data,d)[-1][1]
        for c,s in sorted(data.items()):
            if c[:-4] in EXCLUDED:
                continue
            days = [d-i*DAY for i in range(8,1,-1)]
            bars = [s[x] for x in days if x in s]
            if 0<len(bars)<7 and bounds[c][0]<=days[0] and bounds[c][1]>=days[-1]:
                yield d,c,len(bars),sum(b[2] for b in bars)/len(bars)*7>=cutoff


if __name__=='__main__':
    data = load()
    with open('holes.csv','w') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['day','symbol','observed','possible_top30'])
        out.writerows(holes(data))
