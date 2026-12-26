from flags import *
x=read('delay.csv').merge(events()[['id','yes']],on='id',validate='m:1')
assert len(x)==60508
guard();x['id lag t j fill price f0 yes'.split()].to_csv('delayflags',header=False,index=False,sep=' ')
