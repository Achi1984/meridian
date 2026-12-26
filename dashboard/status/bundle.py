"""Build the separate, public, read-only Neon function from the same view."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
here=Path(__file__).resolve().parent
with ZipFile('algostatus.zip','w',ZIP_DEFLATED) as z:
    for name in ['main.py','index.html','.neon/function.json']:
        z.write(here/name,name)
    z.writestr('view.js',"""const app=document.querySelector('#app');
const access={isUnlocked:()=>true,subscribe:()=>{}};
"""+(here.parent/'algo.js').read_text())
