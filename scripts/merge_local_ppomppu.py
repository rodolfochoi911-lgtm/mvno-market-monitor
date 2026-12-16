"""Backfill a single day using a verified public browser snapshot for Ppomppu."""
import json
import datetime
import sys
import re
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit



def validate(snapshot):
    date = datetime.date.fromisoformat(snapshot['date'])
    if date.isoformat() != snapshot['date']:
        raise ValueError('Use an ISO date')
    posts, pages = snapshot['posts'], snapshot['pages']
    if not isinstance(posts, list) or not posts or not isinstance(pages, list) or len(pages) < 2:
        raise ValueError('Missing posts or listing coverage')
    newest, oldest = [], []
    first_page = pages[0]['page']
    if type(first_page) is not int or first_page < 1:
        raise ValueError('Invalid starting page')
    for i, page in enumerate(pages, first_page):
        if type(page['page']) is not int or page['page'] != i or type(page['rows']) is not int or page['rows'] < 1:
            raise ValueError('Listing pages must be consecutive and non-empty')
        n = datetime.date.fromisoformat(page['newest'])
        o = datetime.date.fromisoformat(page['oldest'])
        if n < o or (newest and (n > newest[-1] or o > oldest[-1])):
            raise ValueError('Listing page dates go out of order')
        newest.append(n)
        oldest.append(o)
    if newest[0] < date or newest[-1] >= date or sum(p['rows'] for p in pages) < len(posts):
        raise ValueError('Snapshot does not cover the full target day')
    if first_page > 1 and oldest[0] <= date:
        raise ValueError('A historical snapshot must start with an entirely newer page')
    records, details = [], {}
    seen_ids = set()
    for item in posts:
        if item['date'] != snapshot['date']:
            raise ValueError('Post is not from target date')
        url = urlsplit(item['link'])
        fields = parse_qs(url.query)
        if (url.scheme, url.netloc, url.path) != ('https', 'www.ppomppu.co.kr', '/zboard/view.php'):
            raise ValueError('Unexpected post source')
        if fields.get('id') != ['phone'] or len(fields.get('no', [])) != 1 or not re.fullmatch(r'[0-9]+', fields['no'][0]):
            raise ValueError('Unexpected post ID')
        if fields['no'][0] in seen_ids or not isinstance(item['title'], str) or not item['title'].strip():
            raise ValueError('Duplicate or untitled post')
        seen_ids.add(fields['no'][0])
        if any(type(item[key]) is not int or item[key] < 0 for key in ('views', 'comments')):
            raise ValueError('Invalid listing counters')
        details[item['link']] = (item.get('content'), item.get('top_comments', []))
        records.append({key: item[key] for key in ('title', 'link', 'views', 'comments')})
        records[-1]['source'] = 'ppomppu'

    for row in sorted(records, key=lambda r: r['views'], reverse=True)[:10]:
        body, comments = details[row['link']]
        if not isinstance(body, str) or not isinstance(comments, list) or not all(isinstance(x, str) for x in comments):
            raise ValueError('Missing verified details for a top post')
    return date.isoformat(), records, details


def main():
    mode, filename = sys.argv[1:3]
    date, records, details = validate(json.loads(Path(filename).read_text(encoding='utf-8')))
    if mode == '--validate':
        return
    if mode != '--merge':
        raise ValueError('Use --validate or --merge')
    sys.argv = [sys.argv[0], date]
    from scripts import monitor_crawler as crawler

    def pp_detail(_driver, link):
        content, comments = details[link]
        if not isinstance(content, str) or not isinstance(comments, list):
            raise ValueError(f'Top post missing verified details: {link}')
        return content[:1500], [comment[:200] for comment in comments[:10]]

    path = Path(f'data/monitoring/data_{crawler.TARGET_DATE}.json')
    if path.exists():
        raise RuntimeError(f'{path} already exists; preserving the earlier collection')

    driver = crawler.get_driver()
    try:
        dc = crawler.get_dc_posts(driver)
        with patch.object(crawler, 'get_ppomppu_detail', pp_detail), \
                patch.object(crawler, 'send_slack_message'):
            crawler.analyze_and_notify(records, dc, driver)
    finally:
        driver.quit()

    log = json.loads(path.read_text(encoding='utf-8'))
    history = json.loads(Path('data/dashboard_history.json').read_text(encoding='utf-8'))
    day, = (row for row in history if row['date'] == crawler.TARGET_DATE)
    expected = {'ppomppu': len(records), 'dc': len(dc)}
    if len(log) != sum(expected.values()) or day['total_volume'] != expected:
        raise RuntimeError('Backfill counts do not reconcile')
    print(f'Validated {crawler.TARGET_DATE}: {expected}')


if __name__ == '__main__':
    main()
