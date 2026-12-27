"""Calendar capacity only. Exact integer arithmetic, no market inputs."""
from math import comb

def rows():
    for n in range(50,337):
        null = alt = 0
        # First boundary from above reaching 80% has smallest null tail.
        for c in range(n,-1,-1):
            m = comb(n,c)
            null += m
            alt += m*13**c*7**(n-c)
            if 5*alt >= 4*20**n:
                yield n,c,2**n//(20*null)
                break

def tail(n,c,p,q):
    return sum(comb(n,k)*p**k*(q-p)**(n-k) for k in range(c,n+1))/q**n

def plan(k,table):
    for n,_,cap in table:
        if cap>=k:
            c=n
            while c>0 and 20*k*sum(comb(n,i) for i in range(c-1,n+1))<=2**n:
                c-=1
            return n,c,tail(n,c,1,2),[tail(n,c,p,20) for p in (11,12,13)]
    return None

if __name__=='__main__':
    data=list(rows())
    peak=max(data,key=lambda r:r[2])
    print("n,c,max K",peak)
    for k in (178,1000,5000,peak[2],peak[2]+1):
        print(k,plan(k,data))
