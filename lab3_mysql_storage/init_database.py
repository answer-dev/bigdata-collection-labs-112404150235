"""实验三：创建spider、三张实验表，参数化新增info测试记录并查询。"""
from contextlib import closing
from pathlib import Path

import pymysql

from db_config import get_config


def main():
    config = get_config()
    server = {k: v for k, v in config.items() if k != 'database'}
    database = config['database']
    with closing(pymysql.connect(**server)) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT VERSION(), CURRENT_USER()')
            print('MySQL版本及当前用户：', cur.fetchone())
            # 数据库名已由get_config严格校验，SQL值均使用参数化语句。
            cur.execute(f'CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET utf8mb4')
        conn.commit()
    with closing(pymysql.connect(**config)) as conn:
        try:
            with conn.cursor() as cur:
                text = (Path(__file__).parent/'schema.sql').read_text(encoding='utf-8')
                text = '\n'.join(line for line in text.splitlines() if not line.lstrip().startswith('--'))
                for statement in text.split(';'):
                    if statement.strip():
                        cur.execute(statement)
                cur.execute('SHOW COLUMNS FROM info')
                if {r[0] for r in cur.fetchall()} != {'id', 'name', 'description'}:
                    raise ValueError('已有info表结构与本实验不同，已停止，未改动原表')
                cur.execute('SHOW INDEX FROM info WHERE Key_name=%s', ('uq_info_name',))
                if not cur.fetchone():
                    raise ValueError('已有info表缺少本实验唯一索引，停止写入')
                cur.execute('INSERT INTO info(name,description) VALUES(%s,%s) '
                            'ON DUPLICATE KEY UPDATE description=VALUES(description)',
                            ('实验三连接测试', 'Python通过PyMySQL参数化写入MySQL'))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    with closing(pymysql.connect(**config)) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT id,name,description FROM info WHERE name=%s', ('实验三连接测试',))
            row = cur.fetchone()
            if not row or row[2] != 'Python通过PyMySQL参数化写入MySQL':
                raise ValueError('info提交后回读失败')
            print('info新增/更新后查询：', row)
            cur.execute('SHOW TABLES')
            print('数据库：', database, '编码：utf8mb4')
            print('数据表：', ', '.join(r[0] for r in cur.fetchall()))
            print('info提交后新连接查询验证通过')


if __name__ == '__main__':
    try:
        main()
    except (pymysql.MySQLError, OSError, ValueError) as error:
        print('初始化失败：', error)
        raise SystemExit(1)
