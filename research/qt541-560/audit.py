from study import pd
a=pd.read_csv('full.csv')
m=pd.read_csv('mismatch.csv')
z=a.merge(m,on=['symbol','start'],validate='many_to_one')
print(z.query('cost==1')[['symbol','start','opening','first','adaptive']])
print(a.query('cost==1').groupby(['symbol','warm']).adaptive.sum())
print(a.query("cost==1 and symbol=='ALGO' and start<'2023'").nsmallest(5,'adaptive'))
