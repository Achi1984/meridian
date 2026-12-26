from itertools import product
from signal_exit_reference import planned_exit
from cadence import schedule, M
from test_cadence import T

count = 0
for h in (240,300,360,420,480):
    for times in ([T], [T,T+h*M]):
        for vols in product((0,1), repeat=7):
            if planned_exit(T,h,times,vols) != schedule(T,h,times,vols):
                raise ValueError((h,times,vols))
            count += 1
print(count,'matches')
