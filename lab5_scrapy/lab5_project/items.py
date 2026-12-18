"""字段声明。房源依任务书使用ShellsItem和三个字段。"""
import scrapy


class ShellsItem(scrapy.Item):
    house = scrapy.Field()
    address = scrapy.Field()
    price = scrapy.Field()


class PoemItem(scrapy.Item):
    title = scrapy.Field()
    author = scrapy.Field()
    dynasty = scrapy.Field()
    category = scrapy.Field()
    content = scrapy.Field()
    url = scrapy.Field()
