"""Secondary diagnostic: align every horizon to the longest clock."""
from horizon150 import build
if __name__=='__main__':
    a=build(paired=True)
    if not (a.groupby('time').h.nunique()==4).all():
        raise ValueError('incomplete')
    a.to_csv('matched.csv',index=False,float_format='%.14g')
