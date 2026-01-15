import json
import re
import itertools
import datetime
import os
from typing import List
from urllib.parse import urlencode

import pandas as pd
import scrapy
from scrapy.http import Request
from scrapy import FormRequest


# from theme_crawler.items import ProductItem, PriceTrendItem
from scrapy.utils.project import get_project_settings
import time

from src.common.get_highest_res_image import get_highest_res_image
from store_crawler.items import ProductItem, PriceTrendItem

class AmazonStoreSpider(scrapy.Spider):
    name = "store_crawler"
    allowed_domains = ["amazon.com", "sellersprite.com"]

    # 卖家精灵登录接口
    sellersprite_signin = "https://www.sellersprite.com/w/user/signin"
    # 卖家精灵历史销量接口
    # sellersprite_competing = "https://www.sellersprite.com/v3/api/competing-lookup"
    sellersprite_competing = "https://www.sellersprite.com/v2/competitor-lookup/chart-monthly.json"
    # 卖家精灵历史价格接口
    sellersprite_price = "https://www.sellersprite.com/v2/keepa/subTrend/us/{asin}?parentModule=ARA"
    # 卖家精灵搜索量接口
    sellersprite_search = "https://www.sellersprite.com/v3/api/product-research/keywordTrend/1?t=3&nrn=3&asin={asin}"

    # Amazon 详情页
    # amazon_detail = 'https://www.amazon.com/-/zh/dp/{asin}'
    amazon_detail = 'https://www.amazon.com/dp/{asin}'
    custom_headers_json = {
        "accept": "application/json, text/plain, */*",
        "content-type": "application/json;charset=UTF-8",
        "origin": "https://www.sellersprite.com",
        "referer": "https://www.sellersprite.com/v3/competitor-lookup",
    }
    custom_headers_form = {
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
        "Origin": "https://www.sellersprite.com",
        "Referer": "https://www.sellersprite.com/v3/competitor-lookup",
    }

    # bsr_url = 'https://www.amazon.com/Best-Sellers-Toys-Games-Kids-Party-Plates/zgbs/toys-and-games/274333011/ref=zg_bs_pg_{page}_toys-and-games?_encoding=UTF8&pg={page}'
    # 在AmazonSpider的__init__方法中，确保all_pages设置正确
    def __init__(self, task_id='111', *args, **kwargs):
        super().__init__(*args, **kwargs)
        # self.keyword = keyword.strip()
        self.task_id = task_id  # 存储 taskid，供 Pipeline 调用
        settings = get_project_settings()
        self.accounts = settings.get("SELLERSPRITE_ACCOUNTS", [])
        self.base_cookie = settings.get("SELLERSPRITE_BASE_COOKIE", {})
        self._account_cycle = itertools.cycle(self.accounts)
        self.seller_cookies = None  # 登录后得到
        self.asins = []
        self.store_url = 'https://www.amazon.com/s?me=A2E0S7XPSWWWMR&marketplaceID=ATVPDKIKX0DER'

        # self.logger.info(f"开始爬取主题为{theme}下，关键词: {keyword}，计划爬取 {self.all_pages} 页")

    # -------------------- 登录 SellerSprite --------------------

    def start_requests(self):
        """第一步：先登录 SellerSprite，拿到关键 cookie。"""
        account = next(self._account_cycle)
        form = account  # 已经是 application/x-www-form-urlencoded 所需键
        yield scrapy.FormRequest(
            self.sellersprite_signin,
            formdata=form,
            headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "Mozilla/5.0"},
            callback=self.after_login,
            dont_filter=True,
        )

    def after_login(self, response):
        if response.status in (200, 302):
            # 从响应里拿 Set-Cookie（Scrapy 提供 cookies 列表）
            ck = {}
            for c in response.headers.getlist("Set-Cookie"):
                text = c.decode("utf-8")
                for k, v in re.findall(r'([^=;\s]+)=(".*?"|[^;,\s]*)', text):
                    if k in ["rank-login-user", "rank-login-user-info", "Sprite-X-Token"]:
                        ck[k] = v.strip('"')
            # 合并固定 cookie
            self.seller_cookies = {**ck, **self.base_cookie}
        if not self.seller_cookies:
            self.logger.warning("登录 SellerSprite 失败，后续接口可能无法返回数据。")

        # 登录成功后，开始爬取指定商家页面
        self.logger.info(f"登录成功，开始爬取{self.store_url}商家页面")
        # https: // www.amazon.com / s?me = A2E0S7XPSWWWMR & marketplaceID = ATVPDKIKX0DER
        payload = {
            'me': 'A18LFT5W37EFXF',
            'marketplaceID': 'ATVPDKIKX0DER'
        }
        yield scrapy.Request(
            url=self.store_url,
            method='GET',
            headers={
                "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0",
                "accept-language": "en-US,en;q=0.9",
                "referer": "https://www.amazon.com/",
            },
            callback=self.parse_store_detail,
            dont_filter=True
        )
            # if self.masterKind == MasterKind.TOYS_AND_GAMES.value and self.slaverKind == SlaverKind.CUPCAKE_STANDS.value:
            #     # 调用详情页
            #     payload = {
            #         "th": "1",
            #     }
            #     yield scrapy.Request(
            #         url=self.amazon_detail.format(asin=asin),
            #         method='GET',
            #         headers={
            #             "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            #             "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            #             "accept-language": "en-US,en;q=0.9",
            #             "referer": "https://www.amazon.com/",
            #         },
            #         callback=self.parse_detail,
            #         meta={'asin': asin},
            #         cb_kwargs={"item": item},
            #         dont_filter=True
            #     )
            # else:
            #     # 调用搜索量
            #     payload = {
            #         "market": "1",
            #         "asins": f'{asin}',
            #     }
            #     yield scrapy.Request(
            #         url=self.sellersprite_search.format(asin=asin),
            #         method='GET',
            #         headers={
            #             "accept": "application/json, text/plain, */*",
            #             "content-type": "application/json;charset=UTF-8",
            #             "user-agent": "Mozilla/5.0",
            #             "referer": "https://www.sellersprite.com/",
            #         },
            #         body=json.dumps(payload),
            #         callback=self.parse_search,
            #         meta={'asin': asin},
            #         cb_kwargs={"item": item},
            #         dont_filter=True
            #     )

    # amazon 店铺产品列表
    def parse_store_detail(self, response):
        text = response.text
        result_component = response.css('span[data-component-type="s-search-results"]')

        if not result_component:
            self.logger.warning("未找到 search-results 组件")
            return

        for asin_item in result_component.css('div[role="listitem"]'):
            asin = asin_item.attrib['data-asin']

            if not asin:
                continue
            product_link = "https://www.amazon.com/dp/" + asin
            title = asin_item.css('h2 span::text').get()
            image_srcset = asin_item.css('img.s-image::attr(srcset)').get()
            image_url = get_highest_res_image(image_srcset)

            item = ProductItem()
            item['asin'] = asin
            item['title'] = title
            item['product_link'] = product_link
            item['image'] = image_url

            # 调用搜索量
            payload = {
                "market": "1",
                "asins": f'{asin}',
            }
            yield scrapy.Request(
                url=self.sellersprite_search.format(asin=asin),
                method='GET',
                headers={
                    "accept": "application/json, text/plain, */*",
                    "content-type": "application/json;charset=UTF-8",
                    "user-agent": "Mozilla/5.0",
                    "referer": "https://www.sellersprite.com/",
                },
                body=json.dumps(payload),
                callback=self.parse_search,
                meta={'asin': asin},
                cb_kwargs={"item": item},
                dont_filter=True
            )


    # 核心搜索词的搜索量
    def parse_search(self, response, item: ProductItem):
        asin = response.meta.get('asin')
        retry_times = response.meta.get('retry_times', 0)
        max_retries = 3

        self.logger.info(
            f"[SEARCH] ASIN {asin} | status={response.status} | retry={retry_times}"
        )

        try:
            data = json.loads(response.text)
        except Exception as e:
            self.logger.error(f"[SEARCH] {asin} JSON decode error: {e}")
            return

        # ---------- 1️⃣ 判断是否需要重试 ----------
        error_codes = {
            "ERR_ROBOT_CHECK",
            "ERR_GLOBAL_SESSION_EXPIRED"
        }

        if data.get("code") in error_codes:
            if retry_times < max_retries:
                self.logger.warning(
                    f"[SEARCH] {asin} {data.get('code')} retry "
                    f"{retry_times + 1}/{max_retries}"
                )

                # 复制当前请求并增加 retry 次数
                req = response.request.copy()
                req.meta['retry_times'] = retry_times + 1
                req.dont_filter = True

                # ⚠️ 关键：稍微拉开时间（配合并发=1）
                import time, random
                time.sleep(random.uniform(5, 10))

                yield req
            else:
                self.logger.error(
                    f"[SEARCH] {asin} 重试次数已用完，依然失败"
                )
            return

        # ---------- 2️⃣ 正常返回，直接保存原始数据 ----------
        item["search_trend"] = data

        self.logger.info(
            f"[SEARCH] {asin} 搜索量保存成功"
        )

        # 请求 SellerSprite 的销量接口
        # data = {
        #     "market": "US",
        #     "monthName": "bsr_sales_nearly",
        #     "asins": [asin],
        #     "page": 1,
        #     "nodeIdPaths": [],
        #     "symbolFlag": False,
        #     "size": 60,
        #     "order": {"field": "amz_unit", "desc": True},
        #     "lowPrice": "N",
        # }
        price_item = PriceTrendItem()
        price_item['asin'] = asin

        # yield Request(
        #     self.sellersprite_competing,
        #     method="POST",
        #     body=json.dumps(data),
        #     headers=self.custom_headers_json,
        #     cookies=self.seller_cookies or {},
        #     callback=self.parse_sales,
        #     cb_kwargs={"item": item, "price_item": price_item},
        #     dont_filter=True,
        # )
        yield FormRequest(
            url=self.sellersprite_competing,
            formdata={
                "asin": asin,
                "marketId": "1",
            },
            headers=self.custom_headers_form,
            cookies=self.seller_cookies or {},
            callback=self.parse_sales,
            cb_kwargs={"item": item, "price_item": price_item},
            dont_filter=True,
        )

    # 销售量
    def parse_sales(self, response, item: ProductItem, price_item: PriceTrendItem):
        try:
            js = response.json()
            # for it in js.get("data", {}).get("items", []):
            #     if it.get("asin") == item["asin"]:
            #         ts_ms = it.get("availableDate")
            #         year = ""
            #         if ts_ms:
            #             dt = datetime.datetime.utcfromtimestamp(ts_ms / 1000)
            #             year = dt.strftime("%Y-%m-%d")
            #         trends = it.get("trends") or []
            #         item["year"] = year
            #         item["sell_trend"] = trends
            #         break
            chart_data = js.get('data',{}).get("chartData", {})
            asinObject = js.get('data',{}).get("asinObj", {})
            trends = []
            for month, info in chart_data.items():
                # month: "2024-10"
                # info: {"totalUnits": 47, ...}

                total_units = info.get("totalUnits")
                if total_units is None:
                    continue

                # "2024-10" -> "202410"
                dk = month.replace("-", "")

                trends.append({
                    "dk": dk,
                    "sales": int(total_units)
                })

            # 按时间排序（非常重要）
            trends.sort(key=lambda x: x["dk"])
            ts_ms = asinObject.get("availableDate",{})
            year = ""
            if ts_ms:
                dt = datetime.datetime.utcfromtimestamp(ts_ms / 1000)
                year = dt.strftime("%Y-%m-%d")
            item["year"] = year
            item["sell_trend"] = trends
        except Exception as e:
            self.logger.debug(f"parse_sales error: {e}")

        # 价格趋势
        url = self.sellersprite_price.format(asin=item["asin"])
        yield Request(
            url,
            headers={
                **self.custom_headers_json,
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            },
            cookies=self.seller_cookies or {},
            callback=self.parse_price,
            cb_kwargs={"item": item, "price_item": price_item},
            dont_filter=True,
        )

    # 价格
    def parse_price(self, response, item: ProductItem, price_item: PriceTrendItem):
        try:
            js = response.json()
            price_trend = js["data"]["keepa"]["keepa"]["price"]
            times = js["data"]["keepa"]['times']
            price = price_trend[-1] if price_trend else "A/N"
        except Exception as e:
            self.logger.debug(f"parse_price error: {e}")
            price_trend = []
            times = []
            price = "A/N"

        # asin、price_trend 和 times 形成json
        price_item['price_trend'] = price_trend
        price_item['times'] = times
        price_item['asin'] = item['asin']
        item['price'] = price
        yield item
        yield price_item
