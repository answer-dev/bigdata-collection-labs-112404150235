"""案例2：从教材百度新闻页面提取热点标题和链接。

依赖 requests、beautifulsoup4、lxml。
只解析首页，news.csv保存到脚本旁。教材内容为历史新闻。
"""

import csv
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup


URL = "http://www.bspider.top/baidunews/"
FIELDS = ["新闻标题", "详情链接"]


def get_html(url):
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    response.encoding = response.apparent_encoding or "utf-8"
    return response.text, response.url


def parse_news(html, base_url):
    """用CSS选择器提取热点区域，过滤占位链接并去重。"""
    soup = BeautifulSoup(html, "lxml")
    links = soup.select(".hotnews a, .focuslistnews a")
    if not links:
        raise ValueError("未匹配到热点区域，请检查网页结构")
    rows, seen = [], set()
    invalid, duplicates = 0, 0
    for link in links:
        title = " ".join(link.get_text(" ", strip=True).split())
        href = (link.get("href") or "").strip()
        if not title or not href or href.startswith("#"):
            invalid += 1
            continue
        absolute_url = urljoin(base_url, href)
        parts = urlsplit(absolute_url)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            invalid += 1
            continue
        key = (title, absolute_url)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        rows.append([title, absolute_url])
    if not rows:
        raise ValueError("热点区域没有有效新闻链接")
    return rows, len(links), invalid, duplicates


def save_csv(rows, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        writer.writerows(rows)
    with open(path, encoding="utf-8-sig", newline="") as file:
        saved = list(csv.reader(file))
    if saved != [FIELDS] + rows:
        raise ValueError("CSV回读结果与解析数据不一致")


def main():
    try:
        html, base_url = get_html(URL)
        rows, matched, invalid, duplicates = parse_news(html, base_url)
        path = Path(__file__).resolve().parent / "news.csv"
        save_csv(rows, path)
        print("案例2：教材百度新闻热点爬取")
        print("来源：", URL, "（历史教学页面）")
        print(f"匹配{matched}个标签，过滤无效{invalid}个，去重{duplicates}个，有效{len(rows)}条")
        for index, row in enumerate(rows[:10], 1):
            print(f"{index}. {row[0]}\n   {row[1]}")
        print("CSV回读检查通过，保存到：", path)
    except (requests.RequestException, OSError, ValueError) as error:
        print("执行失败：", error)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
