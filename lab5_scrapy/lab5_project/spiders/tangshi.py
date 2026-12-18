"""索引分类→唯一详情URL→主诗文，排除推荐与译注。"""
from urllib.parse import urlsplit
import scrapy
from lab5_project.items import PoemItem


class TangshiSpider(scrapy.Spider):
    name = "tangshi"
    allowed_domains = ["www.bspider.top"]
    start_urls = ["http://www.bspider.top/gushiwen/ts/"]
    expected_count = 0

    def __init__(self, max_poems=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.limit = int(max_poems) if max_poems is not None else None
        if self.limit is not None and self.limit < 1:
            raise ValueError("max_poems必须为正整数")

    async def start(self):
        for url in self.start_urls:
            yield scrapy.Request(url, callback=self.parse, errback=self.failed)

    def failed(self, failure):
        self.crawler.stats.inc_value("lab/request_failed")
        self.logger.error("诗文请求失败：%s", failure)

    def parse(self, response):
        targets = {}
        groups = response.xpath('//div[@class="typecont"]')
        for group in groups:
            category = group.xpath('normalize-space(.//div[@class="bookMl"]/strong)').get()
            for link in group.xpath('.//span/a[contains(@href,"/shiwenv_")]'):
                url = response.urljoin(link.attrib["href"])
                targets.setdefault(url, {"category": category,
                                         "index_title": link.xpath('normalize-space(.)').get()})
        self.crawler.stats.set_value("lab/category_count", len(groups))
        self.crawler.stats.set_value("lab/index_unique_count", len(targets))
        selected = list(targets.items())[:self.limit]
        self.expected_count = len(selected)
        if not targets:
            self.crawler.stats.inc_value("lab/parse_failed")
            self.logger.error("唐诗索引为空：%s", response.url)
        for url, info in selected:
            yield scrapy.Request(url, callback=self.parse_poem, errback=self.failed, cb_kwargs=info)

    def parse_poem(self, response, category, index_title):
        # 作品编号对应唯一contson，禁止读取全页所有contson。
        poem_id = urlsplit(response.url).path.rstrip("/").rsplit("shiwenv_", 1)[-1]
        body = response.xpath('//div[@id=$pid]', pid="contson" + poem_id)
        container = body.xpath('parent::div')
        title = container.xpath('normalize-space(./h1)').get()
        author = container.xpath('normalize-space(./p[@class="source"]/a[1])').get()
        dynasty = container.xpath('normalize-space(./p[@class="source"]/a[2])').get()
        lines = [s.strip() for s in body.xpath('.//text()').getall() if s.strip()]
        content = "\n".join(lines)
        if not all([title, author, dynasty, content, category]):
            self.crawler.stats.inc_value("lab/parse_failed")
            self.logger.error("主诗文字段缺失：%s（索引：%s）", response.url, index_title)
            return
        if title != index_title:
            self.logger.warning("索引与详情标题不同：%s / %s", index_title, title)
        yield PoemItem(title=title, author=author, dynasty=dynasty.strip("〔〕"),
                       category=category, content=content, url=response.url)
