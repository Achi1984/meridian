"""Run with the path to the reproduced #2297 ledger.csv."""
import csv, sys
with open(sys.argv[1]) as src, open('controls.csv','w',newline='') as dst:
    writer = csv.DictWriter(dst,fieldnames='day coin rule mode net stress'.split(),
                            extrasaction='ignore',lineterminator='\n')
    writer.writeheader()
    writer.writerows(r for r in csv.DictReader(src) if r['mode'] in ('240','trail'))
