"""Retry missing order books using OKX module 4's alternate /pro/ archive."""
import csv, sys, time
from concurrent.futures import ThreadPoolExecutor
import asks75

base_url=asks75.url

def pro_url(coin,day):
    return base_url(coin,day).replace('/orderbook/L2/','/orderbook/pro/L2/')

def write_groups(f,groups):
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(asks75.FIELDS)
    for group in groups:
        writer.writerows(group)
        f.flush()

if __name__=='__main__':
    i=int(sys.argv[1])
    shards=int(sys.argv[2]) if len(sys.argv)>2 else 8
    if not 0<=i<shards: raise ValueError('shard')
    asks75.deadline=time.monotonic()+250
    asks75.url=pro_url
    with open('failed.csv') as src: data=asks75.jobs(src)
    with ThreadPoolExecutor(2) as pool,open(f'retry{i}.csv','w') as f:
        write_groups(f,pool.map(asks75.collect,data[i::shards]))
