"""Public D7 pre-entry tapes, prior hour only."""
import sys,csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evidence55'))
from archive import probe

if __name__=='__main__':
    i=int(sys.argv[1])
    with open('candidates.csv') as f:
        jobs=[(r['inst'].replace('-USDT-SWAP','USDT'),r['day'],None) for r in csv.DictReader(f) if r['status']=='flat']
    with open(f'tape{i}.csv','w') as f,ThreadPoolExecutor(2) as pool:
        csv.writer(f,lineterminator='\n').writerows(pool.map(probe,jobs[i::4]))
