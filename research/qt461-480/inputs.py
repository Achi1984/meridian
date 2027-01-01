import sys,csv,subprocess
from pathlib import Path
sys.path.insert(0,str(Path('../btc171-180').resolve()))
from sources import collect,ThreadPoolExecutor

days=[r['day'] for r in csv.DictReader(open('../qt161-180/depth_sources.csv'))]
def key(d,k='aggTrades'):
    return f'daily/{k}/ALGOUSDT/ALGOUSDT-{k}-{d}.zip'
def quotes(d):
    url='https://data.binance.vision/data/futures/um/'+key(d,'bookTicker')
    return subprocess.run(['curl','-sIL','--max-time','20','-o','/dev/null','-w','%{http_code}',url],capture_output=True,text=True).stdout
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        Path('quotes.csv').write_text('day,http\n'+''.join(d+','+r+'\n' for d,r in zip(days,pool.map(quotes,days))))
    collect(key(d) for d in days)
