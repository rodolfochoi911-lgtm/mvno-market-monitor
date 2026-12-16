"""Backfill a single day using a verified public browser snapshot for Ppomppu."""
import json
import os
import re
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from scripts import monitor_crawler as crawler


def main():
    snapshot = json.loads(os.environ['PPOMPPU_SNAPSHOT'])
    posts = snapshot['posts']
    if snapshot['date'] != crawler.TARGET_DATE or not posts:
        raise ValueError('Missing snapshot for target date')
    pages = snapshot['pages']
    if len(pages) < 2 or pages[-1][2] >= '26/12/15':
        raise ValueError('Snapshot does not reach an older listing page')

    records, details = [], {}
    for item in posts:
        url = urlsplit(item['link'])
        fields = parse_qs(url.query)
        if (url.scheme, url.netloc, url.path) != ('https', 'www.ppomppu.co.kr', '/zboard/view.php'):
            raise ValueError('Unexpected post source')
        if fields.get('id') != ['phone'] or not re.fullmatch(r'[0-9]+', fields['no'][0]):
            raise ValueError('Unexpected post ID')
        if item['link'] in details or not item['title'].strip():
            raise ValueError('Duplicate or untitled post')
        if any(type(item[key]) is not int or item[key] < 0 for key in ('views', 'comments')):
            raise ValueError('Invalid listing counters')
        details[item['link']] = (item.get('content'), item.get('top_comments', []))
        records.append({key: item[key] for key in ('title', 'link', 'views', 'comments')})
        records[-1]['source'] = 'ppomppu'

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
    expected = {'ppomppu': len(posts), 'dc': len(dc)}
    if len(log) != sum(expected.values()) or day['total_volume'] != expected:
        raise RuntimeError('Backfill counts do not reconcile')
    print(f'Validated {crawler.TARGET_DATE}: {expected}, Ppomppu listing pages: {len(pages)}')


if __name__ == '__main__':
    main()
