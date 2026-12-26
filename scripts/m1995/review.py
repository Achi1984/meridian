"""Private offline review from local extracts. No network or database credentials."""
import argparse,json
from capture import clock,guard
from audit import report
from ranking import export

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('paper',help='JSON row with ledger')
    parser.add_argument('observations',help='JSON array of slot/status/sample')
    parser.add_argument('--ranking',nargs=2,metavar=('BASE','NEW'))
    args=parser.parse_args()
    guard(clock())
    with open(args.paper) as f:state=json.loads(json.load(f)['ledger'].split('```json\n')[1].split('\n```')[0])
    with open(args.observations) as f:rows=json.load(f)
    result=report(state,rows,clock())
    if args.ranking:export(*args.ranking,state,result)
    print(json.dumps(result,allow_nan=False,indent=2))
if __name__=='__main__':main()
