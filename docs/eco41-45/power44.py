"""ECO44 · Conditional design sensitivity, not a registered ALGO/WLD test.

No data inputs. freeze183/STATISTIK.md supplies the single-control design.
observation183/MATRIX.md lists K=178 only as a historical lower-bound
scenario. No admissible upper bound for total selection attempts is known.
Keep the existing sensitivity assumptions from observation183/horizon.py.
K must include any additional selection opportunities across assets/tests.

A unit would have to be an independent, prespecified, paired fixed-risk
interval versus the passive comparator after all costs. Equality is a loss.
Shared signals, repeated fills and overlapping intervals cannot simply be
counted as independent. The null requires conditional win probability <=.5.
Alternative win probabilities are illustrative, never estimated from trades.
Power is for this one sign control, not expected profit or joint acceptance.
Other gates, including the 336-day M19.183 ceiling, are unchanged.
"""
import json

def minimum(k, win_percent, cap=6000):
    """First exact upper binomial test at alpha=.05/k, power>=.80, n>=50."""
    if (type(k) is not int or k < 1 or type(win_percent) is not int
            or win_percent not in (55,60,65) or type(cap) is not int or not 1<=cap<=6000):
        raise ValueError('invalid planning scenario')
    # At n=0: c=1 and mass at c-1 is one. Maintain weighted
    # tail and boundary counts for both laws, with no floating decisions.
    c=1
    mass0=mass1=den0=den1=1
    tail0=tail1=0
    a=win_percent//5
    b=20-a
    for n in range(1,cap+1):
        den0*=2
        den1*=20
        tail0=2*tail0+mass0
        tail1=20*tail1+a*mass1
        if tail0*20*k>den0:
            # Remove outcomes with exactly c wins and advance the boundary.
            mass0=mass0*n//c
            mass1=mass1*n*a//c
            tail0-=mass0
            tail1-=mass1
            c+=1
        else:
            mass0=mass0*n//(n-c+1)
            mass1=mass1*n*b//(n-c+1)
        if n>=50 and 5*tail1>=4*den1:
            return dict(n=n,critical_wins=c,null_tail=tail0/den0,power=tail1/den1)
    return None

def run():
    rows=[dict(k=k,win_percent=p,**minimum(k,p))
          for k in (178,1000,5000) for p in (65,60,55)]
    return dict(state='BLOCKED',actual_k=None,required_algo=None,required_wld=None,
                assumed_independent=True,control='one-sided paired sign only',
                scenarios=rows)
if __name__=='__main__':
    print(json.dumps(run(),indent=2))
