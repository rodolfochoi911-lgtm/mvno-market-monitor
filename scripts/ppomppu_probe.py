from concurrent.futures import ThreadPoolExecutor
import json
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = 'https://api.globalping.io/v1/measurements'
HEADERS = {'Content-Type': 'application/json', 'User-Agent': 'MVNO Monitor connectivity diagnostic'}


def check(page):
    payload = {'type': 'http', 'target': 'www.ppomppu.co.kr',
               'locations': [{'city': 'Seoul'}], 'limit': 8,
               'measurementOptions': {'protocol': 'HTTPS', 'request': {
                   'method': 'GET', 'path': '/zboard/zboard.php',
                   'query': f'id=phone&page={page}'}}}
    try:
        with urlopen(Request(BASE, json.dumps(payload).encode(), HEADERS), timeout=12) as res:
            measurement_id = json.load(res)['id']
    except HTTPError as err:
        print('TEST ERROR', page, err.code, err.read().decode(), flush=True)
        return
    print('MEASUREMENT', page, measurement_id, flush=True)
    for _ in range(14):
        time.sleep(1)
        with urlopen(Request(f'{BASE}/{measurement_id}', headers=HEADERS), timeout=10) as res:
            result = json.load(res)
        if result['status'] != 'in-progress':
            break
    for node in result['results']:
        probe = node['probe']
        row = node['result']
        body = row.get('rawBody') or ''
        title = re.search(r'<title[^>]*>([^<]+)', body, re.I)
        print('SEOUL', page, probe['network'], probe.get('asn'), row.get('statusCode'),
              len(body), bool(re.search(r'phone|ppomppu', title[1], re.I)) if title else False,
              'forum-marker', bool(re.search(r'bid_phone|revolution_main_table|id=phone', body, re.I)),
              'bounded', row.get('truncated'), flush=True)


with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(check, (1, 2)))
