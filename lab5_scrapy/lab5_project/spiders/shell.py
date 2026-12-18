"""房源教学快照：首页十条，不将页面总数当采集条数。"""
import scrapy
from lab5_project.items import ShellsItem


class ShellSpider(scrapy.Spider):
    name = "shell"
    allowed_domains = ["www.bspider.top"]
    start_urls = ["http://www.bspider.top/fangke/pg1/"]
    expected_count = 0

    async def start(self):
        for url in self.start_urls:
            yield scrapy.Request(url, callback=self.parse, errback=self.failed)

    def failed(self, failure):
        self.crawler.stats.inc_value("lab/request_failed")
        self.logger.error("房源请求失败：%s", failure)

    def parse(self, response):
        # class按完整词匹配，避免把相似类名算入列表。
        cards = response.xpath('//li[contains(concat(" ",normalize-space(@class)," ")," resblock-list ")]')
        self.expected_count = len(cards)
        self.crawler.stats.set_value("lab/source_row_count", len(cards))
        seen = set()
        if not cards:
            self.crawler.stats.inc_value("lab/parse_failed")
            self.logger.error("房源列表为空：%s", response.url)
        for card in cards:
            # 相对于当前li提取，防止不同楼盘字段错配。
            house = card.xpath('normalize-space(.//div[@class="resblock-name"]/a[normalize-space(@class)="name"])').get()
            address = card.xpath('normalize-space(.//a[@class="resblock-location"])').get()
            price = card.xpath('normalize-space(.//div[@class="main-price"])').get()
            if not all([house, address, price]):
                self.crawler.stats.inc_value("lab/parse_failed")
                self.logger.error("必要字段缺失：%r", [house, address, price])
                continue
            key = (house, address)
            if key in seen:
                self.expected_count -= 1
                self.crawler.stats.inc_value("lab/duplicate_source_rows")
                continue
            seen.add(key)
            yield ShellsItem(house=house.strip(), address=address.strip(), price=price.strip())
