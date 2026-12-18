"""爬取教材历史图书首页，写入MySQL并重新连接核对；不访问详情页。"""
from decimal import Decimal
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
import pymysql
import requests

from db_config import get_config, save_and_verify, url_hash

URL = 'http://www.bspider.top/doubanbook/'


def get_html():
    response = requests.get(URL, timeout=15)
    response.raise_for_status()
    response.encoding = response.apparent_encoding or 'utf-8'
    return response.text, response.url


def parse_books(html, base_url=URL):
    soup = BeautifulSoup(html, 'lxml')
    rows, seen = [], set()
    for ul in soup.select('ul.cover-col-4'):
        heading = ul.find_previous('h2')
        heading_text = heading.get_text(' ', strip=True) if heading else ''
        if heading_text.startswith('非虚构类'):
            category = '非虚构类'
        elif heading_text.startswith('虚构类'):
            category = '虚构类'
        else:
            raise ValueError('图书分类标题变化，请检查网页')
        for item in ul.select(':scope > li'):
            frame = item.select_one('.detail-frame')
            link = frame.select_one('h2 a') if frame else None
            if link is None or not link.get('href'):
                raise ValueError('图书容器缺少标题链接')
            title = link.get_text(' ', strip=True)
            detail_url = urljoin(base_url, link['href'])
            parts = urlsplit(detail_url)
            if not title or parts.scheme not in ('http', 'https') or not parts.netloc:
                raise ValueError('图书标题或链接无效')
            key = url_hash(detail_url)
            if key in seen:
                continue
            seen.add(key)
            def text(css):
                element = frame.select_one(css)
                return element.get_text(' ', strip=True) if element else ''
            raw_rating = text('p.rating')
            rating = Decimal(raw_rating) if re.fullmatch(r'\d+(?:\.\d+)?', raw_rating) else None
            if rating is not None and not Decimal('0') <= rating <= Decimal('10'):
                raise ValueError('图书评分超出0—10范围')
            if rating is not None and rating != rating.quantize(Decimal('0.1')):
                raise ValueError('评分精度变化，不能静默截断')
            rows.append((title, category, rating, raw_rating, text('p.color-gray'),
                         text('p.detail'), detail_url, key))
    if not rows:
        raise ValueError('未找到图书，网页可能已改变或返回验证页')
    return rows


def main():
    html, base_url = get_html()
    rows = parse_books(html, base_url)
    config = get_config()
    before, after = save_and_verify(config, 'douban_books', rows)
    print('案例1：豆瓣图书历史教学页面 → spider.douban_books')
    print('来源：', URL)
    print(f'本次有效图书：{len(rows)}条；未评分：{sum(r[2] is None for r in rows)}条（SQL NULL）')
    print(f'写入前总数：{before}；写入后总数：{after}；净新增：{after-before}')
    print('本次所有记录已提交，新连接逐项查询核对通过')
    print('数据库回读一致的前5条记录：书名 / 类别 / 评分 / 作者出版信息')
    for row in rows[:5]:
        print(' / '.join(str(value) if value is not None else 'NULL' for value in (row[0], row[1], row[2], row[4])))


if __name__ == '__main__':
    try:
        main()
    except (requests.RequestException, pymysql.MySQLError, OSError, ValueError) as error:
        print('图书入库失败：', error)
        raise SystemExit(1)
