from stat21 import read,guard
q=read('../v44/events18.csv')
assert q.id.is_unique and len(q)==15127 and q.phase.isin([1,2,3]).all()
guard()
q[['id','phase']].to_csv('phase.txt',index=False,header=False,sep=' ')
