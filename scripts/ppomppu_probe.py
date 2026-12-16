from concurrent.futures import ThreadPoolExecutor
import requests
from bs4 import BeautifulSoup
from scripts.monitor_crawler import PPOMPPU_HEADERS, _list_rows

BASE = 'https://www.ppomppu.co.kr'


def check(path):
    try:
        r = requests.get(BASE + path, headers=PPOMPPU_HEADERS, timeout=18)
        soup = BeautifulSoup(r.content, 'html.parser')
        print(path, 'status', r.status_code, 'bytes', len(r.content), 'mime',
              r.headers.get('Content-Type'), 'content-length', r.headers.get('Content-Length'),
              'items', len(soup.find_all('item')), 'rows', len(_list_rows(r.text, 'ppomppu')),
              flush=True)
    except Exception as error:
        print(path, type(error).__name__, str(error), flush=True)


with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(check, ['/zboard/zboard.php?id=phone', '/zboard/zboard.php?id=phone&page=1',
                          '/zboard/zboard.php?id=phone&page=2', '/rss.php?id=phone']))
