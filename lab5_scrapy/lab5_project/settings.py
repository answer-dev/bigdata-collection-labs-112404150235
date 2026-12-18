"""限速、有限重试、CSV Pipeline与真实统计。"""
from pathlib import Path

BOT_NAME = "lab5_project"
SPIDER_MODULES = ["lab5_project.spiders"]
NEWSPIDER_MODULE = "lab5_project.spiders"
ROBOTSTXT_OBEY = True
USER_AGENT = "Lab5TeachingCrawler/1.0 (educational Scrapy exercise)"
CONCURRENT_REQUESTS = 2
CONCURRENT_REQUESTS_PER_DOMAIN = 2
DOWNLOAD_DELAY = 1.0
RANDOMIZE_DOWNLOAD_DELAY = True
DOWNLOAD_TIMEOUT = 20
RETRY_TIMES = 2
ITEM_PIPELINES = {"lab5_project.pipelines.CsvPipeline": 300}
EXTENSIONS = {"lab5_project.pipelines.RunSummary": 500}
OUTPUT_DIR = str(Path(__file__).resolve().parents[2] / "output")
TELNETCONSOLE_ENABLED = False
LOG_LEVEL = "INFO"
