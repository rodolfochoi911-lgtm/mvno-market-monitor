from bs4 import BeautifulSoup
import requests

sources = [
    ('desktop', 'https://www.ppomppu.co.kr/zboard/zboard.php?id=phone&page=1',
     '#revolution_main_table tr.baseList a.baseList-title'),
    ('mobile', 'https://m.ppomppu.co.kr/new/bbs_list.php?id=phone&page=1',
     '.bbsList .hybrid-skin-li a[href*="bbs_view.php"][href*="id=phone"]'),
]
for name, url, selector in sources:
    try:
        response = requests.get(url, timeout=18, headers={
            'Accept': 'text/html,application/xhtml+xml',
            'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.7',
        })
        soup = BeautifulSoup(response.content, 'html.parser')
        print('SOURCE', name, 'HTTP', response.status_code, 'BYTES', len(response.content),
              'POSTS', len(soup.select(selector)), flush=True)
    except requests.RequestException as error:
        print('SOURCE', name, type(error).__name__, flush=True)
