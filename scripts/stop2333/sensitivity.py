"""Exploratory check on common coverage after observing missing depth."""
from replay import load,study
a=load()
s=study(a[a.depth.notna()])
print(s.query("mode=='hold' and rule in ['all','book']")[['block','rule','n','net','stress','vs_base']].round(2))
