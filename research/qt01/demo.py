"""Synthetic sessions only. Two updates and one identical retry."""
from datetime import date,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import math
import subprocess
import sys


def fixture():
    days=[date(2025,1,1)+timedelta(days=i) for i in range(260)]
    cal=[d for d in days if d.weekday()<5]
    return cal,[(d,100+2*math.sin(i/2)+i/20) for i,d in enumerate(cal)]


if __name__=='__main__':
    cal,bars=fixture()
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        calendar=folder/'calendar'
        data=folder/'bars.csv'
        calendar.write_text(''.join(f'{d}\n' for d in cal))
        for n in (120,160,160):
            data.write_text('date,symbol,close,final\n'+''.join(f'{d},DEMO,{p},1\n' for d,p in bars[:n]))
            subprocess.run([sys.executable,str(Path(__file__).with_name('trader.py')),calendar,data,
                            folder/'demo.db','--symbol','DEMO','--kind','synthetic','--cost','base',
                            '--freeze',str(cal[119]),'--as-of',str(cal[n-1])],check=True)
