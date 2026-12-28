from depth import table,D,median,need,csv,sys
def groups():
    allrows=table('ALGO200.csv')
    for kind in ('static','paired'):
        for h in ('120','240','all'):
            base=[x for x in allrows if x['kind']==kind and h in (x['h'],'all')]
            rows=[x for x in base if x['status']=='ok']
            def values(k):return [D(x[k]) for x in rows]
            def total(k):return sum(values(k))
            need(total('total')==total('depth')+total('fees')+total('half_spreads'),'sum')
            funding=total('funding') if kind=='paired' else None
            yield dict(kind=kind,h=h,count=len(rows),missing=len(base)-len(rows),
                min_levels=min(values('ask_levels')),median_levels=median(values('ask_levels')),max_levels=max(values('ask_levels')),
                median_buy_depth=median(values('buy_depth')),median_buy_depth_bp=median(values('buy_depth_bp')),
                median_buy=median(values('buy_cost')),median_total=median(values('total')),median_bp=median(values('total_bp')),
                median_double_fee=median(values('double_fee')),fees=total('fees'),spread=total('half_spreads'),
                depth=total('depth'),total=total('total'),funding=funding,mean_including_funding=(total('total')+funding)/len(rows) if funding is not None else None)
if __name__=='__main__':
    data=list(groups())
    w=csv.DictWriter(sys.stdout,fieldnames=data[0],lineterminator='\n')
    w.writeheader()
    w.writerows(data)
