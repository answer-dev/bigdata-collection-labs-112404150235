"""本机数据库连接与持久化验证。不在源码中保存密码。"""
from contextlib import closing
from getpass import getpass
from hashlib import sha256
import os
import re

import pymysql


BOOK_FIELDS = ('title', 'category', 'rating', 'rating_text', 'publication_info',
               'summary', 'detail_url', 'url_hash')
HOUSE_FIELDS = ('title', 'details_text', 'total_price_text', 'unit_price_text',
                'detail_url', 'url_hash')
TABLE_FIELDS = {'douban_books': BOOK_FIELDS, 'anjuke_houses': HOUSE_FIELDS}


def get_config():
    database = os.getenv('MYSQL_DATABASE', 'spider')
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', database):
        raise ValueError('数据库名只允许字母、数字及下划线，且不能以数字开头')
    password = os.getenv('MYSQL_PASSWORD')
    if password is None:
        password = getpass('请输入本机MySQL密码（不回显）：')
    return dict(host=os.getenv('MYSQL_HOST', '127.0.0.1'),
                port=int(os.getenv('MYSQL_PORT', '3306')),
                user=os.getenv('MYSQL_USER', 'root'), password=password,
                database=database, charset='utf8mb4', connect_timeout=8,
                read_timeout=15, write_timeout=15, autocommit=False)


def url_hash(url):
    return sha256(url.encode('utf-8')).hexdigest()


def save_and_verify(config, table, rows):
    """参数化写入，提交后重新连接，逐项核对本次记录；返回行数变化。"""
    fields = TABLE_FIELDS[table]  # 表名与字段均来自固定白名单
    if not rows:
        raise ValueError('没有有效记录，拒绝执行入库')
    keys = [r[-1] for r in rows]
    if len(set(keys)) != len(keys):
        raise ValueError('本次解析存在重复链接，请先去重')
    names = ', '.join(f'`{f}`' for f in fields)
    marks = ', '.join(['%s'] * len(fields))
    updates = ', '.join(f'`{f}`=VALUES(`{f}`)' for f in fields if f != 'url_hash')
    sql = f'INSERT INTO `{table}` ({names}) VALUES ({marks}) ON DUPLICATE KEY UPDATE {updates}'
    with closing(pymysql.connect(**config)) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM `{table}`')
                before = cur.fetchone()[0]
                cur.executemany(sql, rows)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    # 使用新连接，验证的是真正提交的数据，而非尚未提交的事务内结果。
    with closing(pymysql.connect(**config)) as conn:
        with conn.cursor() as cur:
            for row in rows:
                cur.execute(f'SELECT {names} FROM `{table}` WHERE url_hash=%s', (row[-1],))
                if cur.fetchone() != tuple(row):
                    raise ValueError('数据库回读记录与本次解析值不一致')
            cur.execute(f'SELECT COUNT(*) FROM `{table}`')
            after = cur.fetchone()[0]
    return before, after
