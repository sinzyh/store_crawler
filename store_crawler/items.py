import scrapy



class ProductItem(scrapy.Item):
    asin = scrapy.Field()
    product_link = scrapy.Field()
    title = scrapy.Field()
    image = scrapy.Field()
    price = scrapy.Field()
    page = scrapy.Field()
    sell_trend = scrapy.Field()
    year = scrapy.Field()
    search_trend = scrapy.Field()
    # 材质
    material = scrapy.Field()
    # 形状
    shape = scrapy.Field()


class PriceTrendItem(scrapy.Item):
    asin = scrapy.Field()
    price_trend = scrapy.Field()
    times = scrapy.Field()