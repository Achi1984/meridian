"""Verify the frozen OHLCV and funding inputs for all three November periods."""

from pathlib import Path
import hashlib, json

files = {}
for year in (2024, 2025, 2026):
    symbols = json.loads(Path(f"coins{year}.json").read_text())
    for s in [*symbols, "BTCUSDT"]:
        for k in ["1m", "fundingRate"]:
            if s == "BTCUSDT" and k != "1m":
                continue
            f = Path(f"data/{s}-{k}-{year}-11.zip")
            with f.open("rb") as h:
                files[f.name] = hashlib.file_digest(h, "sha256").hexdigest()
dest = Path("inputs.sha256")
out = "".join(f"{v}  data/{k}\n" for k, v in sorted(files.items()))
if dest.exists():
    if dest.read_text() != out:
        raise ValueError("input revision")
else:
    dest.write_text(out)
