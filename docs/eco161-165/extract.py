"""Rebuild ALGO slices from existing pinned archives when available."""
import timeline,slices,sys
def targets():
    for row in timeline.run():
        if row['minutes']!=240:
            yield 'ALGO',row['entry_log']
            yield 'ALGO',row['exit_log']
if __name__=='__main__':
    slices.targets=targets
    slices.run(timeline.root/'books120',timeline.root/sys.argv[1])
    import zipfile,tempfile,json
    with tempfile.TemporaryDirectory() as d:
        path=timeline.root/sys.argv[1]
        z=timeline.root/d/'extra.zip'
        t,=[x['exit_log'] for x in timeline.run() if x['minutes']==480 and x['n']==3]
        name=slices.filename('ALGO',t)
        with zipfile.ZipFile(z,'w') as f:f.write(sys.argv[2],name)
        updates=slices.extract((z,name,name,'778d07dfacb7f71379ad8c627d09428270ec0be79d1a9618bf7cc90fb4588de4',[t],path))
        index=json.loads((path/'index.json').read_text())
        index[str(t)]=updates[t]
        (path/'index.json').write_text(json.dumps(index,sort_keys=True,indent=2))
