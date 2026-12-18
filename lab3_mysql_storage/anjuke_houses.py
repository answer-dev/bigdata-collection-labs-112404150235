"""教材房源页面入库；验证页明确失败，可导入用户合法保存的真实列表HTML。"""
import argparse
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, UnicodeDammit
import pymysql
import requests

from db_config import get_config, save_and_verify, url_hash

URL = 'http://www.bspider.top/anjuke/'


def parse_houses(html, base_url=URL):
    soup = BeautifulSoup(html, 'lxml')
    text = soup.get_text(' ', strip=True)
    page_title = soup.title.get_text(' ', strip=True) if soup.title else ''
    if '访问验证' in page_title or '系统检测到您正在使用网页抓取工具' in text:
        raise ValueError('指定页面返回访问验证，没有可用房源；未连接数据库，未执行房源写入')
    cards = soup.select('.property, .zu-itemmod, li.list-item')
    rows, seen = [], set()
    for card in cards:
        link = card.select_one('a.property-ex, .house-title a, .house-details a, a[data-sign="true"]')
        if link is None:
            raise ValueError('房源卡片链接结构不匹配，请依据实际HTML调整选择器')
        title_node = card.select_one('.property-content-title-name, .house-title, h3')
        title = (title_node or link).get_text(' ', strip=True)
        href = (link.get('href') or '').strip()
        if not title or not href or href.startswith('#'):
            raise ValueError('房源标题或链接为空')
        url = urljoin(base_url, href)
        parts = urlsplit(url)
        if parts.scheme not in ('http', 'https') or not parts.netloc:
            raise ValueError('房源链接不是有效HTTP(S)地址')
        key = url_hash(url)
        if key in seen:
            continue
        seen.add(key)
        def value(css):
            node = card.select_one(css)
            return node.get_text(' ', strip=True) if node else ''
        rows.append((title, card.get_text(' ', strip=True),
                     value('.property-price-total, .price-det'),
                     value('.property-price-average, .unit-price'), url, key))
    if not rows:
        raise ValueError('没有匹配到真实房源，停止入库；可提供老师发放的真实列表HTML')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html', type=Path, help='从本地真实房源列表HTML读取')
    parser.add_argument('--base-url', default=URL, help='本地HTML中相对链接的原始页面地址')
    args = parser.parse_args()
    if args.html:
        html = UnicodeDammit(args.html.read_bytes(), is_html=True).unicode_markup
        if html is None:
            raise ValueError('本地HTML编码无法识别')
        base_url = args.base_url
        print('读取本地真实HTML：', args.html.resolve())
    else:
        response = requests.get(URL, timeout=15)
        response.raise_for_status()
        response.encoding = response.apparent_encoding or 'utf-8'
        html, base_url = response.text, response.url
        print('来源：', URL, 'HTTP状态：', response.status_code)
    rows = parse_houses(html, base_url)
    config = get_config()
    before, after = save_and_verify(config, 'anjuke_houses', rows)
    print(f'本次有效房源：{len(rows)}条；写入前：{before}；写入后：{after}；净新增：{after-before}')
    print('已提交，新连接逐项核对通过')
    for row in rows[:5]:
        print(row[0], row[2], row[3], row[4])


if __name__ == '__main__':
    try:
        main()
    except (requests.RequestException, pymysql.MySQLError, OSError, ValueError) as error:
        print('房源案例未完成：', error)
        raise SystemExit(1)
