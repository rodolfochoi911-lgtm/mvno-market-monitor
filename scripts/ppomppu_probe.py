"""Check existing public archive snapshots; never ask the archive to crawl."""
from concurrent.futures import ThreadPoolExecutor
from json import load
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = "https://archive.org/wayback/available?"
SITE = "https://www.ppomppu.co.kr/zboard/"
TARGETS = {
    "forum-list": SITE + "zboard.php?id=phone",
    "known-post-1": SITE + "view.php?id=phone&no=3941003",
    "known-post-2": SITE + "view.php?id=phone&no=3940999",
}
DAY = "20261215"

def check(item):
    tag, url = item
    request = BASE + urlencode({"url": url, "timestamp": DAY})
    try:
        with urlopen(request, timeout=18) as response:
            snapshot = load(response).get("archived_snapshots", {}).get("closest", {})
            stamp = snapshot.get("timestamp", "")
            return tag, response.status, stamp, bool(snapshot.get("available") and stamp[:8] == DAY)
    except HTTPError as exc:
        return tag, exc.code, "", False
    except (URLError, TimeoutError, ValueError) as exc:
        return tag, type(exc).__name__, "", False

with ThreadPoolExecutor(max_workers=3) as pool:
    rows = list(pool.map(check, TARGETS.items()))

for tag, status, stamp, same_day in rows:
    print(f"ARCHIVE {tag} HTTP={status} nearest={stamp or 'none'} same_day={same_day}", flush=True)
if not all(row[-1] for row in rows):
    raise SystemExit("Archive coverage insufficient for the sample day")
