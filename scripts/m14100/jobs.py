from pathlib import Path
import sys,csv
sys.path.insert(0,'../m1485')
import universe as u

def targets(root):
    u.AGES=(21,28,30,35,42)
    for c,d,age,a,_ in u.load(root):
        if all(d+i*u.D in a for i in range(-age,6)):
            yield c,str(d),age,a[d][0],a[d+5*u.D][0],sum(a[d-i*u.D][2] for i in range(2,7))/5

if __name__=='__main__':
    with open('jobs.csv','w') as f:
        csv.writer(f,lineterminator='\n').writerows((c,d,k) for c,d,k,*_ in targets(Path(sys.argv[1])))
