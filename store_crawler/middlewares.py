
import random
from scrapy import signals

class RandomUserAgentMiddleware:
    UAS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36 Edg/140.0.0.0",
    ]

    def process_request(self, request, spider):
        request.headers.setdefault("User-Agent", random.choice(self.UAS))
        request.headers.setdefault("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8")
        request.headers.setdefault("Accept-Language", "en-US,en;q=0.9")
        request.headers.setdefault("Connection", "keep-alive")


# class RandomProxyMiddleware:
#     """为请求随机设置代理（需提供代理列表）"""
#     PROXIES = [
#         "http://wuxiaohui:wxh412829@60.188.69.226:30182",
#         # 添加你的可用代理
#     ]
#
#     def process_request(self, request, spider):
#         proxy = random.choice(self.PROXIES)
#         request.meta["proxy"] = proxy


class TutorialSpiderMiddleware:
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    def spider_opened(self, spider):
        spider.logger.info("Spider opened: %s" % spider.name)
