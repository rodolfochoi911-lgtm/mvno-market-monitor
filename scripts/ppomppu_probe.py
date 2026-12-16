"""Read-only connectivity test for Ppomppu's public phone-forum RSS."""
from datetime import timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree

URL = "https://www.ppomppu.co.kr/rss.php?id=phone"
KST = timezone(timedelta(hours=9))

try:
    with urlopen(Request(URL, headers={"Accept": "application/rss+xml, application/xml"}), timeout=15) as res:
        body = res.read(512 * 1024 + 1)
        print(f"RSS HTTP {res.status}; bytes={len(body)}; type={res.headers.get_content_type()}; final={res.geturl()}", flush=True)
except HTTPError as exc:
    raise SystemExit(f"RSS HTTP {exc.code}") from None
except (URLError, TimeoutError) as exc:
    raise SystemExit(f"RSS request failed: {exc}") from None

if len(body) > 512 * 1024:
    raise SystemExit("Unexpected RSS response size")

try:
    root = ElementTree.fromstring(body)
except ElementTree.ParseError:
    raise SystemExit("Response was not valid XML") from None

channel = root.find("channel")
if root.tag != "rss" or channel is None or "id=phone" not in channel.findtext("link", ""):
    raise SystemExit("Response was not the phone-forum RSS feed")

items = channel.findall("item")
if not items:
    raise SystemExit("No RSS items received")

dates = []
for item in items:
    if not all((item.findtext(field) or "").strip() for field in ("title", "link", "pubDate")):
        raise SystemExit("RSS item missing title, link, or date")
    dates.append(parsedate_to_datetime(item.findtext("pubDate")).astimezone(KST))

print(f"RSS items={len(items)}; oldest KST={min(dates).isoformat()}; newest KST={max(dates).isoformat()}", flush=True)
