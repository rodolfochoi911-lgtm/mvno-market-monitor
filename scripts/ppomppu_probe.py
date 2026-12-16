"""Read-only check of Ppomppu's officially documented recent-posts index."""
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen

URL = "https://www.ppomppu.co.kr/all_bbs.php"

class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.phone = set()
        self.posts = set()
        self.pages = set()

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        u = urlparse(dict(attrs).get("href", ""))
        q = parse_qs(u.query)
        if u.path.endswith("/view.php") and "id" in q and "no" in q:
            key = (q["id"][0], q["no"][0])
            self.posts.add(key)
            if key[0] == "phone":
                self.phone.add(key[1])
        if u.path.endswith("all_bbs.php") and "page" in q:
            self.pages.add(q["page"][0])

try:
    with urlopen(URL, timeout=14) as res:
        data = res.read(2_000_001)
        charset = res.headers.get_content_charset() or "utf-8"
        print(f"RECENT index status={res.status} bytes={len(data)} charset={charset}", flush=True)
except HTTPError as exc:
    raise SystemExit(f"RECENT index HTTP {exc.code}") from None
except (URLError, TimeoutError) as exc:
    raise SystemExit(f"RECENT index failed: {exc}") from None

if not data or len(data) > 2_000_000:
    raise SystemExit("RECENT index empty or exceeds diagnostic limit")

p = Index()
p.feed(data.decode(charset, errors="replace"))
print(f"RECENT index posts={len(p.posts)} phone_posts={len(p.phone)} page_links={sorted(p.pages)}", flush=True)
if not p.posts:
    raise SystemExit("No forum post links parsed")
