"""Download only the three SpecMine v1.0 files RQ3 needs (~1.7 GB) from the 5.3 GB Zenodo zip.

The zip stores its members uncompressed, so each member is fetched with parallel HTTP range
requests instead of downloading the whole archive.

Usage: python -m rq3.download [OUT_DIR]     (default: data/specmine-full)
Writes: OUT_DIR/data/spec_files.parquet, OUT_DIR/data/spec_content_features.parquet, OUT_DIR/specs.jsonl.gz
"""
import concurrent.futures as cf, struct, sys, urllib.request
from pathlib import Path

URL = "https://zenodo.org/api/records/22102780/files/specmine.zip/content"   # SpecMine v1.0, doi 10.5281/zenodo.22102779
WANT = {"specmine-zenodo/data/spec_content_features.parquet": "data/spec_content_features.parquet",
        "specmine-zenodo/data/spec_files.parquet": "data/spec_files.parquet",
        "specmine-zenodo/specs.jsonl.gz": "specs.jsonl.gz"}
from .common import FULL
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else FULL


def get(a, b=None, tries=6):
    rng = f"bytes={a}-{b}" if b is not None else f"bytes={a}"
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, headers={"Range": rng}), timeout=180) as r:
                return r.read(), r.headers.get("Content-Range")
        except Exception as e:
            err = e
    raise err


def index():
    tail, cr = urlopen_tail(1 << 20)
    total = int(cr.split("/")[1]); base = total - len(tail)
    j = tail.rfind(b"PK\x06\x06")                          # zip64 end of central directory
    cdsize, cdoff = struct.unpack("<QQ", tail[j + 40:j + 56])
    cd = tail[cdoff - base:cdoff - base + cdsize] if cdoff >= base else get(cdoff, cdoff + cdsize - 1)[0]
    p, out = 0, {}
    while p < len(cd):
        h = struct.unpack("<4s6H3L5H2L", cd[p:p + 46]); n, e, c = h[10], h[11], h[12]
        name = cd[p + 46:p + 46 + n].decode(); comp, off = h[8], h[16]
        ex, q = cd[p + 46 + n:p + 46 + n + e], 0
        while q < len(ex):                                  # zip64 extra field: sizes/offset
            tid, sz = struct.unpack("<HH", ex[q:q + 4])
            if tid == 1:
                d, k = ex[q + 4:q + 4 + sz], 0
                if h[9] == 0xFFFFFFFF: k += 8
                if comp == 0xFFFFFFFF: comp = struct.unpack("<Q", d[k:k + 8])[0]; k += 8
                if off == 0xFFFFFFFF: off = struct.unpack("<Q", d[k:k + 8])[0]
            q += 4 + sz
        out[name] = (h[4], comp, off); p += 46 + n + e + c
    return out


def urlopen_tail(n):
    with urllib.request.urlopen(urllib.request.Request(URL, headers={"Range": f"bytes=-{n}"}), timeout=180) as r:
        return r.read(), r.headers["Content-Range"]


def fetch(name, dest, method, comp, off):
    assert method == 0, f"{name} is compressed inside the zip; this script expects stored members"
    h, _ = get(off, off + 29); n, e = struct.unpack("<HH", h[26:30]); start = off + 30 + n + e
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "wb") as f: f.truncate(comp)
    CH = 32 << 20

    def part(s):
        d, _ = get(start + s, start + min(s + CH, comp) - 1)
        with open(dest, "r+b") as f: f.seek(s); f.write(d)
        return len(d)
    done = 0
    with cf.ThreadPoolExecutor(12) as ex:
        for k in ex.map(part, range(0, comp, CH)):
            done += k; print(f"\r{dest.name}: {done / 1e6:,.0f} / {comp / 1e6:,.0f} MB", end="", flush=True)
    print()


if __name__ == "__main__":
    idx = index()
    for member, rel in WANT.items():
        fetch(member, OUT / rel, *idx[member])
    print("done ->", OUT)
