"""One GET to Ppomppu's public keyword search for a known forum title."""
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse, parse_qs
from urllib.request import urlopen

EXPECTED = "3941003"
params = {"bbs_cate": "2", "bbs_id": "", "keyword": "E심전문가",
          "order_type": "date", "page_no": "1", "page_size": "20",
          "search_type": "sub_memo"}
url = "https://www.ppomppu.co.kr/search_bbs.php?" + urlencode(params)

class SearchPage(HTMLParser):
    matches = set()
    field_names = set()
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in ("input", "select") and values.get("name"):
            self.field_names.add(values["name"])
        if tag == "a":
            u = urlparse(values.get("href") or "")
            q = parse_qs(u.query)
            if u.path.endswith("/view.php") and q.get("id") == ["phone"]:
                self.matches.update(q.get("no", []))

try:
    with urlopen(url, timeout=14) as res:
        raw = res.read(1_000_001)
        codec = res.headers.get_content_charset() or "utf-8"
        print(f"SEARCH HTTP {res.status}; bytes={len(raw)}", flush=True)
except HTTPError as exc:
    raise SystemExit(f"SEARCH HTTP {exc.code}") from None
except (URLError, TimeoutError) as exc:
    raise SystemExit(f"SEARCH request failed: {exc}") from None

if not raw or len(raw) > 1_000_000:
    raise SystemExit("SEARCH response empty or larger than diagnostic limit")

parser = SearchPage()
parser.feed(raw.decode(codec, errors="replace"))
print(f"SEARCH phone_post_links={len(parser.matches)} known_post_found={EXPECTED in parser.matches}", flush=True)
print("SEARCH date fields:", sorted(n for n in parser.field_names if any(key in n.lower() for key in ("date", "start", "end", "period"))), flush=True)
if EXPECTED not in parser.matches:
    raise SystemExit("Known recent forum post not found")
