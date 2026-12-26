from algo import *
import hashlib
if __name__=='__main__':
    guard()
    root=Path(sys.argv[1])
    for name,pin in json.loads(Path(__file__).with_name('pins.json').read_text()).items():
        guard()
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=pin:raise ValueError(name)
