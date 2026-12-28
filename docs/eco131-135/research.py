"""Instrument metadata only. No strategy signals or returns."""
from audit import read,require,D,json
def sources():
    notes=read('raw135/notes.json')
    fiscal=read('raw135/auctions.json')
    require(len(fiscal['data'])==int(fiscal['meta']['total-count']),'pagination')
    fd={(x['cusip'],x['auction_date']):D(x['high_yield']) for x in fiscal['data'] if x['original_security_term']=='10-Year' and x['security_type']=='Note'}
    td={(x['cusip'],x['competitiveAuctionCloseDate'][:10]):D(x['highYield']) for x in notes if x['inflationProtected']=='No'}
    require(all(v<= '2026-11-30' for k,v in td),'cutoff')
    require(all(td[k]==fd[k] for k in td.keys() & fd.keys()),'yield mismatch')
    eps=read('raw135/eps.json')
    filings=read('raw135/ibm.json')
    days={x['filingDate'] for x in filings if '2.02' in x['items'] and x['form']=='8-K'}
    announced={x['reportedDate'] for x in eps}
    require(max(days|announced)<='2026-11-30','cutoff')
    return dict(auction_count=len(td),matches=len(td.keys()&fd.keys()),missing_from_fiscal=sorted(td.keys()-fd.keys()),
                fiscal_last=max(x['auction_date'] for x in fiscal['data']),eps_events=len(eps),
                same_date=sorted(days&announced),unmatched_8k=sorted(days-announced),first_release_verified=False,
                point_in_time_estimate_verified=False,eligible=False)
if __name__=='__main__':print(json.dumps(sources(),indent=2))
