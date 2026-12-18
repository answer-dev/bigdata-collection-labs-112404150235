# 大数据采集与处理实验三：MySQL数据存储

用 Python、PyMySQL 与本机 MySQL 完成建库建表、图书首页解析及持久化验证。

## 当前实测情况

- MySQL 8.0.46，数据库 `spider`；`info` 测试记录已提交并通过新连接查询核对。
- 教材图书首页实际解析40本，已写入 `douban_books`；11本无数值评分，保存为SQL `NULL`。
- 第二次运行图书脚本，表中仍为40条，净新增0条；本次全部字段均经过新连接回读比较。
- 安居客教学地址实际返回“访问验证”页。`anjuke_houses.py` 明确以退出码1停止，未执行房源写入；案例2尚未完成，不能将验证页当作房源数据。

数据来自2021年的历史教学页面，不代表当前图书榜单或实时房源。

## 文件

| 文件 | 作用 |
| --- | --- |
| `init_database.py` | 建库、建表，新增或更新固定的info测试记录并查询 |
| `schema.sql` | 三张实验表的结构 |
| `db_config.py` | 读取连接配置、参数化批量写入、提交后重新连接验证 |
| `douban_books.py` | 解析书名、分类、可空评分、评分原文、作者出版信息、简介、详情地址 |
| `anjuke_houses.py` | 房源解析与入库入口，先检查验证页；支持本地真实HTML |

## 运行

先启动本机MySQL服务，并在本目录执行：

```powershell
python -m pip install -r requirements.txt
python init_database.py
python douban_books.py
python anjuke_houses.py
```

默认连接 `127.0.0.1:3306`，用户 `root`，数据库 `spider`。每个脚本需要数据库时，会提示输入密码，输入不回显；源码没有默认密码。

可用 `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、`MYSQL_DATABASE` 配置环境。`MYSQL_PASSWORD` 也受支持，但不要将密码或含密码的脚本提交到仓库。初次建库需要具有建库建表权限的本机账号。

`schema.sql` 不创建数据库；通常直接运行初始化脚本即可。已有不兼容的 `info` 表会停止写入，请改用单独的实验数据库，不要清空原表。

## 安居客案例如何继续

本次指定地址只包含访问验证提示。若老师提供真实房源列表HTML，或你从正常可访问的页面合法保存了HTML，可执行：

```powershell
python anjuke_houses.py --html "D:\路径\房源列表.html" --base-url "原页面完整地址"
```

当前解析器支持 `.property`、`.zu-itemmod`、`li.list-item` 卡片中的常见标题、详情链接、价格区域。由于指定网页没有可用房源，这些选择器尚未用真实房源验证；应先检查实际HTML并按需调整，不能仅凭脚本存在就声称入库成功。脚本拒绝空列表、验证页、缺少标题或无效链接。

## 查看数据库结果

```sql
USE spider;
SELECT * FROM info;
SELECT title, category, rating FROM douban_books ORDER BY id LIMIT 5;
SELECT COUNT(*) AS total, SUM(rating IS NULL) AS missing_rating FROM douban_books;
SELECT COUNT(*) AS houses FROM anjuke_houses;
```

SQL值使用 `%s` 占位符。数据库名经严格校验，写入表名和字段使用白名单。提交前失败会回滚本次数据写入，并关闭连接；MySQL的建表DDL本身会隐式提交。通过详情链接的SHA-256唯一键避免重复新增；再次运行会更新本实验表中相同链接对应的字段，不执行删除或清空。

来源：[教材图书页](http://www.bspider.top/doubanbook/)、[教材房源页](http://www.bspider.top/anjuke/)。
