from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


def read(url):
    try:
        response = requests.get(url, timeout=12)
        doc = BeautifulSoup(response.content, 'html.parser')
        rows = doc.select('#revolution_main_table tr.baseList a.baseList-title')
        print('PUBLIC', url, response.status_code, len(response.content), len(rows),
              response.url, flush=True)
        if rows:
            return urljoin(response.url, rows[0]['href'])
    except requests.RequestException as error:
        print('PUBLIC', url, type(error).__name__, str(error), flush=True)


urls = [
    'https://smtp1.ppomppu.co.kr/zboard/zboard.php?id=phone',
    'https://smtp1.ppomppu.co.kr/zboard/zboard.php?id=phone&page=2',
    'https://www.ppomppu.co.kr/zboard/zboard.php?id=phone&page=2&divpage=712',
]
with ThreadPoolExecutor(max_workers=3) as executor:
    details = list(executor.map(read, urls))
if details[0]:
    result = requests.get(details[0], timeout=12)
    doc = BeautifulSoup(result.content, 'html.parser')
    print('DETAIL', result.status_code, len(result.content),
          bool(doc.select_one('.JS_ContentMain,td.board-contents,td.han')), result.url, flush=True)
