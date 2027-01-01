"""Only the instrumentation retains one timing per event. Use short smoke data."""
import gzip
import json
from pathlib import Path
import resource
import sys
import tempfile
from time import perf_counter
from compact import archive, lines, record, replay


def benchmark(path):
    with tempfile.TemporaryDirectory() as d:
        normal = Path(d)/'normal.gz'
        packed = Path(d)/'data.bz2'
        first = None
        with gzip.open(path,'rb') as src, gzip.open(normal,'wb',compresslevel=2) as out:
            for line in lines(src):
                t,e = record(line)
                if first is None:
                    first = t
                out.write(json.dumps([t,e],separators=(',',':')).encode()+b'\n')
        if first is None or t <= first:
            raise ValueError('no interval')
        begin = perf_counter()
        meta = archive(normal,packed)
        write_ms = (perf_counter()-begin)*1000
        reference = replay([path])
        times = []
        begin = perf_counter()
        result = replay([packed],times)
        elapsed = (perf_counter()-begin)*1000
        if result != reference:
            raise ValueError('different replay')
        times.sort()
        a,b = normal.stat().st_size, packed.stat().st_size
        return dict(**result,record_sha256=meta['sha256'],first_ms=first,last_ms=t,
                    original_gzip_bytes=Path(path).stat().st_size,
                    qt221_gzip2_bytes=a,qt241_bz2_bytes=b,
                    savings_percent=round(100*(1-b/a),2),
                    estimated_90d_GB=round(b*90*86400*1000/(t-first)/1e9,3),
                    pack_verify_ms=round(write_ms,2),replay_ms=round(elapsed,2),
                    engine_p99_us=round(times[(99*len(times)-1)//100]/1000,2),
                    process_peak_rss_linux_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    print(json.dumps(benchmark(sys.argv[1]),indent=2))
