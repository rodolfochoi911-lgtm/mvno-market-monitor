from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import requests

from scripts import monitor_crawler as crawler

URL = 'https://www.ppomppu.co.kr/zboard/zboard.php?id=phone&page=1'


def inspect(method, html):
    soup = BeautifulSoup(html, 'html.parser')
    text = soup.get_text(' ', strip=True).lower()
    markers = [key for key in ('forbidden', 'access denied', 'captcha', 'just a moment',
                               'cloudflare', '차단', '휴대폰포럼') if key in text]
    print(method, 'chars', len(html), 'tables', len(soup.find_all('table')),
          'post_links', len(soup.select('a[href*="view.php?id=phone"]')),
          'listing', bool(soup.select_one('#revolution_main_table')), 'markers', markers,
          flush=True)
    print(method, 'parsed_rows', len(crawler._list_rows(html, 'ppomppu')), flush=True)


response = requests.get(URL, headers=crawler.PPOMPPU_HEADERS, timeout=20)
print('requests', response.status_code, urlsplit(response.url).hostname,
      urlsplit(response.url).path, response.headers.get('Content-Type'), flush=True)
inspect('requests', response.text)
driver = crawler.get_driver()
try:
    driver.get(URL)
    print('chrome', urlsplit(driver.current_url).hostname, urlsplit(driver.current_url).path,
          flush=True)
    inspect('chrome', driver.page_source)
finally:
    driver.quit()
