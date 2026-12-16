import os
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
import sys

import pandas as pd

with patch.object(sys, 'argv', ['monitor_crawler.py']):
    from scripts import monitor_crawler as crawler
from scripts.brand_rules import matches_brand
from scripts.market_metrics import build_source_breakdowns, extract_top_keywords


def page(date, number, title='알뜰폰 요금 질문', views='1,234'):
    return f'<table><tr><td><a href="view.php?id=phone&no={number}"><font class="list_title">{title}</font></a></td><td title="{date} 12:00:00">{date}</td><td class="baseList-views">{views}</td></tr></table>'


class MarketRegressionTests(unittest.TestCase):
    def test_source_breakdowns_reconcile_to_combined_metrics(self):
        posts = pd.DataFrame([
            {'source': 'ppomppu', 'title': '유모바일 추천인 혜택'},
            {'source': 'dc', 'title': '유모바일 추천인 문의'},
            {'source': 'dc', 'title': '프리티 셀프개통'},
        ])
        top_keywords = extract_top_keywords(posts)
        brands, keywords = build_source_breakdowns(
            posts, [word for word, _ in top_keywords]
        )

        self.assertEqual(2, brands['ppomppu']['유모바일'] + brands['dc']['유모바일'])
        self.assertEqual(1, brands['dc']['프리티'])
        for word, total in top_keywords:
            self.assertEqual(total, keywords['ppomppu'][word] + keywords['dc'][word])

    def test_non_brand_mentions_are_excluded(self):
        for text, brand in [('세븐일레븐 우주패스 쓰레기봉투', '세븐모바일'), ('아이폰 에어 skt 기변 64', 'SKT_Air'), ('3사 관련된 이야기는 괜찮네', '이야기모바일'), ('다음 페이지 어디 있나요', '이지모바일')]:
            with self.subTest(text=text):
                self.assertFalse(matches_brand(text, brand))

    def test_real_brand_mentions_are_kept(self):
        for text, brand in [('세븐모바일 요금제', '세븐모바일'), ('7모 가입', '세븐모바일'), ('에어 무제한으로 사용', 'SKT_Air'), ('이야기모바일 가입', '이야기모바일'), ('KG는 슬슬 다시 열자', 'KG모바일')]:
            with self.subTest(text=text):
                self.assertTrue(matches_brand(text, brand))

    def test_backfill_reaches_beyond_page_eleven(self):
        pages = [page('26.09.08', i) for i in range(12)] + [page('26.09.07', 12), page('26.09.06', 13)]
        with patch.object(crawler, 'TARGET_DATE', '2026-09-07'), patch.object(crawler, '_get_html', side_effect=pages), patch.object(crawler.time, 'sleep'):
            result = crawler.get_ppomppu_posts(None)
        self.assertEqual(1, len(result))
        self.assertIn('no=12', result[0]['link'])

    def test_block_page_is_failure_not_zero(self):
        with patch.object(crawler, '_get_html', return_value='<h1>403 Forbidden</h1>'):
            with self.assertRaises(RuntimeError):
                crawler.get_ppomppu_posts(None)

    def test_ppomppu_retries_empty_http_success_then_parses_listing(self):
        empty = Mock(status_code=200, text='')
        target = Mock(status_code=200, text=page('26.09.07', 1))
        older = Mock(status_code=200, text=page('26.09.06', 2))
        with patch.object(crawler, 'TARGET_DATE', '2026-09-07'), \
                patch.object(crawler.requests, 'get', side_effect=[empty, target, older]) as get, \
                patch.object(crawler.time, 'sleep') as sleep:
            self.assertEqual(1, len(crawler.get_ppomppu_posts(None)))
        self.assertEqual(get.call_args_list[0], get.call_args_list[1])
        sleep.assert_any_call(1)

    def test_ppomppu_reports_persistent_empty_http_success(self):
        empty = Mock(status_code=200, text=' ')
        with patch.object(crawler.requests, 'get', return_value=empty) as get, \
                patch.object(crawler.time, 'sleep'), \
                self.assertRaisesRegex(RuntimeError, 'HTTP 200, empty body after 3 attempts'):
            crawler.get_ppomppu_posts(None)
        self.assertEqual(3, get.call_count)

    def test_ppomppu_does_not_retry_forbidden(self):
        response = crawler.requests.Response()
        response.status_code = 403
        with patch.object(crawler.requests, 'get', return_value=response) as get, \
                self.assertRaisesRegex(RuntimeError, 'Ppomppu listing p1: 403'):
            crawler.get_ppomppu_posts(None)
        get.assert_called_once()

    def test_page_limit_is_failure(self):
        with patch.object(crawler, 'TARGET_DATE', '2026-09-07'), patch.object(crawler, 'MAX_PAGES', 1), patch.object(crawler, '_get_html', return_value=page('26.09.08', 1)), patch.object(crawler.time, 'sleep'):
            with self.assertRaises(RuntimeError):
                crawler.get_ppomppu_posts(None)

    def test_verified_zero_is_valid(self):
        with patch.object(crawler, 'TARGET_DATE', '2026-09-07'), patch.object(crawler, '_get_html', return_value=page('26.09.06', 1)):
            self.assertEqual([], crawler.get_ppomppu_posts(None))

    def test_repeated_page_is_rejected(self):
        with patch.object(crawler, 'TARGET_DATE', '2026-09-07'), patch.object(crawler, '_get_html', return_value=page('26.09.07', 1)), patch.object(crawler.time, 'sleep'):
            with self.assertRaises(RuntimeError):
                crawler.get_ppomppu_posts(None)

    def test_posts_are_deduplicated_across_pages(self):
        pages = [page('26.09.07', 1), page('26.09.07', 1) + page('26.09.07', 2), page('26.09.06', 3)]
        with patch.object(crawler, 'TARGET_DATE', '2026-09-07'), patch.object(crawler, '_get_html', side_effect=pages), patch.object(crawler.time, 'sleep'):
            self.assertEqual(2, len(crawler.get_ppomppu_posts(None)))

    def test_dc_comma_view_count(self):
        html = '<tr class="ub-content us-post"><td class="gall_tit"><a href="/x">글</a></td><td class="gall_date" title="2026-09-07 12:00"></td><td class="gall_count">1,234</td></tr>'
        self.assertEqual(1234, crawler._list_rows(html, 'dc')[0]['views'])

    def test_dc_retries_empty_page_and_keeps_target_date_posts(self):
        pages = iter(['<title>Service unavailable</title>'] + [
            f'<tr class="ub-content us-post"><td class="gall_tit"><a href="/{day}">글</a></td>'
            f'<td class="gall_date" title="2026-09-{day} 12:00"></td></tr>'
            for day in ('07', '06')
        ])
        driver = Mock()

        def load_page(url):
            driver.current_url = url
            reload_page()

        def reload_page():
            driver.page_source = next(pages)

        driver.get.side_effect = load_page
        driver.refresh.side_effect = reload_page
        with patch.object(crawler, 'TARGET_DATE', '2026-09-07'), patch.object(crawler.time, 'sleep'):
            result = crawler.get_dc_posts(driver)
        self.assertEqual(['https://gall.dcinside.com/07'], [post['link'] for post in result])
        urls = [call.args[0] for call in driver.get.call_args_list]
        self.assertEqual(['1', '2'], [url.rsplit('=', 1)[1] for url in urls])
        driver.refresh.assert_called_once_with()

    def test_dc_stops_when_page_stays_empty(self):
        driver = Mock(page_source='<title>Service unavailable</title>')
        driver.get.side_effect = lambda url: setattr(driver, 'current_url', url)
        with patch.object(crawler.time, 'sleep'), self.assertRaisesRegex(RuntimeError, 'dc p1:'):
            crawler.get_dc_posts(driver)
        driver.refresh.assert_called_once_with()

    def test_test_mode_has_no_writes_or_notification(self):
        old_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as temp:
            try:
                os.chdir(temp)
                with patch.object(crawler, 'TEST_MODE', True), patch.object(crawler.requests, 'post') as post:
                    crawler.analyze_and_notify([], [], None)
                    post.assert_not_called()
                    self.assertEqual([], list(Path(temp).iterdir()))
            finally:
                os.chdir(old_cwd)

    def test_corrupt_history_is_not_overwritten(self):
        old_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as temp:
            try:
                os.chdir(temp)
                Path('data').mkdir()
                path = Path('data/dashboard_history.json')
                path.write_text('broken', encoding='utf-8')
                with self.assertRaises(json.JSONDecodeError):
                    crawler.analyze_and_notify([], [], None)
                self.assertEqual('broken', path.read_text(encoding='utf-8'))
            finally:
                os.chdir(old_cwd)


if __name__ == '__main__':
    unittest.main()
