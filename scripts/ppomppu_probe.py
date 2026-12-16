import re
import requests
from bs4 import BeautifulSoup

base = 'https://m.ppomppu.co.kr/new/'
with requests.Session() as session:
    for page in (1, 2):
        url = f'{base}bbs_list.php?id=phone&page={page}'
        response = session.get(url, timeout=16)
        print('MOBILE', page, response.status_code, len(response.content), response.url, flush=True)
        soup = BeautifulSoup(response.content, 'html.parser')
        links = soup.select('a[href*="bbs_view.php"][href*="id=phone"]')
        print('LINKS', len(links), flush=True)
        for link in links[:3]:
            print('STRUCTURE', link.get('href'), [(tag.name, tag.get('class')) for tag in [link, *list(link.parents)[:4]]],
                  [(tag.name, tag.get('class'), bool(re.search(r'\\d\\d[-:]\\d\\d', tag.get_text()))) for tag in link.find_all(limit=15)], flush=True)
        if page == 1 and links:
            from urllib.parse import urljoin
            detail = session.get(urljoin(url, links[0]['href']), timeout=16)
            print('DETAIL', detail.status_code, len(detail.content), detail.url, flush=True)
            root = BeautifulSoup(detail.content, 'html.parser')
            print('DETAIL TAGS', [(tag.name, tag.get('id'), tag.get('class')) for tag in root.select('[id*="memo"],[id*="content"],[class*="memo"],[class*="comment"],[class*="view-content"]')[:28]], flush=True)
