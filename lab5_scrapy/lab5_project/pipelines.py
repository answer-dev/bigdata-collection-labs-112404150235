"""CSV写入与回读；结束时以真实条数判定完整或部分结果。"""
import csv
import json
from pathlib import Path
from datetime import datetime
from scrapy import signals
from scrapy.exceptions import DropItem
from itemadapter import ItemAdapter


class CsvPipeline:
    @classmethod
    def from_crawler(cls, crawler):
        obj = cls()
        obj.crawler = crawler
        return obj

    def open_spider(self, spider):
        self.root = Path(self.crawler.settings["OUTPUT_DIR"])
        self.root.mkdir(parents=True, exist_ok=True)
        self.fields = (["house", "address", "price"] if spider.name == "shell" else
                       ["title", "author", "dynasty", "category", "content", "url"])
        self.temp = self.root / (spider.name + ".tmp.csv")
        self.file = self.temp.open("w", encoding="utf-8-sig", newline="")
        self.writer = csv.DictWriter(self.file, fieldnames=self.fields)
        self.writer.writeheader()
        self.rows = []
        self.seen = set()

    def process_item(self, item, spider):
        data = ItemAdapter(item).asdict()
        if any(not str(data.get(k, "")).strip() for k in self.fields):
            raise DropItem("必要字段为空")
        key = data.get("url") or (data["house"], data["address"])
        if key in self.seen:
            raise DropItem("重复数据：" + str(key))
        self.seen.add(key)
        self.writer.writerow(data)
        self.rows.append(data)
        return item

    def close_spider(self, spider):
        self.file.close()
        with self.temp.open(encoding="utf-8-sig", newline="") as file:
            actual = list(csv.DictReader(file))
        if actual != self.rows:
            raise ValueError("CSV回读与采集结果不一致")
        self.crawler.stats.set_value("lab/csv_verified", True)
        self.crawler.stats.set_value("lab/saved_count", len(actual))


class RunSummary:
    @classmethod
    def from_crawler(cls, crawler):
        obj = cls()
        obj.crawler = crawler
        crawler.signals.connect(obj.closed, signal=signals.spider_closed)
        return obj

    def closed(self, spider, reason):
        stats = self.crawler.stats.get_stats()
        saved = stats.get("lab/saved_count", 0)
        errors = sum(stats.get(k, 0) for k in
                     ["lab/request_failed", "lab/parse_failed", "item_dropped_count", "spider_exceptions/count"])
        complete = (reason == "finished" and saved > 0 and saved == spider.expected_count
                    and errors == 0 and stats.get("lab/csv_verified") is True)
        root = Path(self.crawler.settings["OUTPUT_DIR"])
        temp = root / (spider.name + ".tmp.csv")
        result = root / (spider.name + (".csv" if complete else "_partial.csv"))
        if temp.exists():
            temp.replace(result)
        summary = {
            "spider": spider.name, "recorded_at": datetime.now().astimezone().isoformat(),
            "scope": "房源第一页" if spider.name == "shell" else
                     ("限量验证" if spider.limit else "索引全部唯一详情链接"),
            "finish_reason": reason, "complete_for_scope": complete,
            "expected_count": spider.expected_count, "saved_count": saved,
            "error_count": errors, "csv_verified": stats.get("lab/csv_verified", False),
            "csv_file": str(result), "stats": stats,
        }
        (root / (spider.name + "_summary.json")).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        spider.logger.info("运行汇总：scope=%s expected=%s saved=%s complete=%s CSV=%s",
                           summary["scope"], spider.expected_count, saved, complete, result)
