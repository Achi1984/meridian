"""Optional independent check using Claude artifact #3705."""
from study import study
from kelly_ref import weight
count=0

def check(x):
    global count
    count+=1
    return weight(list(map(float,x)))

if __name__=='__main__':
    study(check)
    print(count)
