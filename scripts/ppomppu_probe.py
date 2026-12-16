from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

options = Options()
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
options.add_argument('--lang=ko-KR')
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=options)
driver.set_page_load_timeout(25)
try:
    for name, url, selector in [
        ('desktop', 'https://www.ppomppu.co.kr/zboard/zboard.php?id=phone&page=1',
         '#revolution_main_table tr.baseList a.baseList-title'),
        ('mobile', 'https://m.ppomppu.co.kr/new/bbs_list.php?id=phone&page=1',
         '.bbsList .hybrid-skin-li a[href*="bbs_view.php"][href*="id=phone"]'),
    ]:
        try:
            driver.get(url)
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            print('HEADED', name, 'POSTS', len(soup.select(selector)), 'PAGE-LENGTH',
                  len(driver.page_source), 'TITLE', driver.title, 'FORBIDDEN',
                  'forbidden' in soup.get_text(strip=True).lower(), flush=True)
        except WebDriverException as error:
            print('HEADED', name, error.__class__.__name__, flush=True)
finally:
    driver.quit()
