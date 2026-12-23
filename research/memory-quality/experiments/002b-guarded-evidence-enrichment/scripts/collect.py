"""Explicit public allowlist. Run against reviewed scratch data into a NEW output."""
import base64, gzip, re, json, sys, zipfile, zlib
from pathlib import Path

w = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(exist_ok=True)


def review(data, label):
    unsafe = rb"/Users/|/private/|/tmp/|Bearer [^ ]+|BEGIN .*PRIVATE KEY|client-key-data|client-certificate-data|dev-admin-token|@[^ ]+\.com|127\.0\.0\.1:[0-9]+/[A-Za-z0-9]{18}"
    for blob in set(re.findall(rb"eyJ[A-Za-z0-9+/=_-]{30,}", data)):
        info = json.loads(base64.b64decode(blob))
        assert set(info) == {"reason", "evidence", "at"}, label
    m = re.search(unsafe, data)
    if m:
        raise ValueError((label, m.start()))


for arm in ["A", "B", "B2E07", "B2E08-correct", "D"]:
    with zipfile.ZipFile(
        out / (arm + ".zip"), "x", compression=zipfile.ZIP_DEFLATED
    ) as z:
        for f in sorted((w / arm).glob("*/*")):
            assert f.name in [
                "main.jsonl",
                "post-restart.jsonl",
                "manifest.json",
                "cluster-control.jsonl",
            ]
            data = f.read_bytes()
            review(data, f)
            z.writestr(str(f.relative_to(w / arm)), data)
for batch in sys.argv[3:]:
    d = out / batch
    d.mkdir()
    if batch == "boundary":
        for f in sorted((w / batch).glob("boundary-*.jsonl")):
            data = f.read_bytes()
            review(data, f)
            (d / f.name).write_bytes(data)
        continue
    for f in sorted((w / batch).glob("*/run.json")):
        name = f.parent.name
        meta = f.read_bytes()
        review(meta, name)
        (d / (name + ".json")).write_bytes(meta)
        raw = f.with_name("trace.gz").read_bytes()
        if batch == "benchmark" and name == "S17-1-100-legacy-1000":
            data = zlib.decompressobj(-15).decompress(raw[10:])
        elif batch == "scaling":
            data = zlib.decompressobj(31).decompress(raw)
        else:
            data = gzip.decompress(raw)
        review(data, name)
        (d / (name + ".jsonl.gz")).write_bytes(raw)
