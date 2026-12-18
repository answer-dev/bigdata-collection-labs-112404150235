"""案例1：中国大学排名网页解析与CSV保存。

依赖 requests、beautifulsoup4、lxml。
直接运行本文件，school.csv将保存到脚本旁。教材页面为历史排名。
"""

import csv
from pathlib import Path

import requests
from bs4 import BeautifulSoup


URL = "http://www.bspider.top/gaosan/"
FIELDS = ["学校名称", "总分", "全国排名", "星级排名", "办学层次"]


def get_html(url):
    """发送GET请求，检查HTTP状态并处理网页编码。"""
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    response.encoding = response.apparent_encoding or "utf-8"
    return response.text


def parse_ranking(html):
    """先定位排名表，再逐行提取五个字段，跳过表头。"""
    soup = BeautifulSoup(html, "lxml")
    for table in soup.select("table"):
        rows = table.select("tbody > tr")
        if not rows:
            rows = table.select("tr")
        if not rows:
            continue
        header = [cell.get_text(" ", strip=True) for cell in rows[0].select("th, td")]
        if header != ["名次"] + FIELDS:
            continue
        data = []
        for row in rows[1:]:
            cells = [cell.get_text(" ", strip=True) for cell in row.select("td")]
            if len(cells) != 6 or not cells[0].isdigit():
                raise ValueError("排名表数据行结构变化，请检查网页")
            if not cells[1]:
                raise ValueError("排名记录缺少学校名称")
            # 教材原表部分学校未提供总分等字段，原样保留空值。
            data.append(cells[1:])
        if not data:
            raise ValueError("排名表中没有有效学校记录")
        return data
    raise ValueError("未找到指定字段的排名表，请检查网页结构")


def save_csv(rows, path):
    """覆盖写入，使用带BOM的UTF-8，便于表格软件显示中文。"""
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
        rows = parse_ranking(get_html(URL))
        path = Path(__file__).resolve().parent / "school.csv"
        save_csv(rows, path)
        print("案例1：中国大学排名爬取")
        print("来源：", URL, "（教材历史排名页面）")
        print("有效学校记录：", len(rows), "条（已跳过表头）")
        print("字段：", "、".join(FIELDS))
        for index, name in enumerate(FIELDS):
            missing = sum(not row[index] for row in rows)
            if missing:
                print(f"原网页的{name}缺失{missing}条，CSV原样保留为空")
        for row in rows[:10]:
            print(" | ".join(row))
        print("CSV回读检查通过，保存到：", path)
    except (requests.RequestException, OSError, ValueError) as error:
        print("执行失败：", error)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
