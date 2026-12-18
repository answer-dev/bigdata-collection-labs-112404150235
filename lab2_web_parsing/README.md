# 网页解析实验

使用 Requests 获取教材网页，以 BeautifulSoup 的 lxml 解析器和 CSS 选择器提取数据，保存为 CSV。

## 安装和运行

在本文件所在目录运行以下命令，也可以在 PyCharm 中分别右键运行两个 Python 文件。

```powershell
python -m pip install -r requirements.txt
python university_ranking.py
python baidu_news.py
```

## 案例1 中国大学排名

- 教材网址为 http://www.bspider.top/gaosan/ ，页面内容是2021年的历史排名。
- `university_ranking.py` 从排名表提取学校名称、总分、全国排名、星级排名、办学层次。
- 输出文件为脚本所在目录的 `school.csv`。
- 本次实跑得到820条学校记录，已跳过表头。原表248条总分为空，程序按原值保留，并在控制台说明。

## 案例2 百度新闻热点

- 教材网址为 http://www.bspider.top/baidunews/ ，内容为历史教学示例。
- `baidu_news.py` 提取 `.hotnews a` 和 `.focuslistnews a` 的标题与链接，补全相对地址，过滤无效链接，并按标题和链接去重。
- 输出文件为脚本所在目录的 `news.csv`。
- 本次匹配132个标签，过滤4个无效标签、去除1条重复记录，保存127条有效记录。程序只解析首页，不请求详情页面，因此未检查历史详情链接当前是否仍可访问。

两个脚本均处理HTTP错误、超时、文件错误和网页结构异常。CSV使用 `utf-8-sig` 编码，带字段表头。每次运行覆盖输出文件，并重新读入核对数据。网站内容发生变化时，记录数可能随之改变。
