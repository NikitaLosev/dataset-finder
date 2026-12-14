"""Проверка полноты меток судьи: python3 scripts/check_labels.py <judge> <part>"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
judge, part = sys.argv[1], sys.argv[2]
batch = (ROOT / "judgments" / "batches" / f"part{part}.md").read_text(encoding="utf-8")
expected = set(re.findall(r"^## (q\d+) \| doc \d+ \| (.+)$", batch, re.M))
path = ROOT / "judgments" / "labels" / f"{judge}_part{part}.jsonl"
rows = (
    [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if path.exists()
    else []
)
pairs = [(r.get("query_id"), r.get("doc_id")) for r in rows]
bad = [r for r in rows if r.get("label") not in (0, 1, 2)]
missing = sorted(expected - set(pairs))
extra = sorted(set(pairs) - expected)
dups = len(pairs) - len(set(pairs))
print(
    f"expected {len(expected)}, got {len(pairs)}, missing {len(missing)}, extra {len(extra)}, duplicates {dups}, bad labels {len(bad)}"
)
if not missing and not extra and not dups and not bad:
    print("OK")
else:
    print("FIX missing:", missing[:15], "extra:", extra[:15])
    sys.exit(1)
