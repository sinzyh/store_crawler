# bsr_crawler/pipelines.py（修改 ExcelPipeline）
import datetime
import json
import os
import pandas as pd
from itemadapter import ItemAdapter

from store_crawler.items import ProductItem, PriceTrendItem


# from theme_crawler.items import PriceTrendItem, ProductItem


class ExcelPipeline:
    """收集所有 Item，收尾时导出全部数据到 xlsx（关联 taskid，文件存于 crawler_output 文件夹）"""

    def __init__(self, out_dir):
        self._items = []
        self._out_dir = out_dir  # 基础输出目录（从配置获取）
        self.item_count = 0
        self.task_id = None  # 从爬虫实例获取的 taskid
        # self.keyword = None  # 从爬虫实例获取的 keyword

    @classmethod
    def from_crawler(cls, crawler):
        out_dir = crawler.settings.get("EXCEL_OUT_DIR", ".")
        os.makedirs(out_dir, exist_ok=True)  # 确保基础目录存在
        return cls(out_dir)

    def process_item(self, item, spider):
        # 只处理 ProductItem，忽略 PriceTrendItem（价格趋势数据由 PriceTrendJsonPipeline 处理）
        if not isinstance(item, ProductItem):
            return item
        
        if self.task_id is None:
            self.task_id = spider.task_id  # 从爬虫实例获取 taskid
        # if self.keyword is None:
        #     self.keyword = spider.keyword  # 从爬虫实例获取 keyword
        self.item_count += 1
        if self.item_count % 10 == 0:
            spider.logger.debug(f"已收集 {self.item_count} 条数据（taskid: {self.task_id}）")
        self._items.append(ItemAdapter(item).asdict())
        return item

    def close_spider(self, spider):
        total = len(self._items)
        spider.logger.info(f"爬虫结束，共收集到 {total} 条数据（taskid: {self.task_id}）")

        if not self._items:
            spider.logger.warning(f"没有收集到任何数据，不生成Excel文件（taskid: {self.task_id}）")
            return

        try:
            # 1. 获取当前日期，格式为 YYYY-MM-DD
            current_date = datetime.datetime.now().strftime("%Y-%m-%d")
            
            # 2. 定义输出路径：根目录/crawler_output/当前日期
            # 获取项目根目录（tutorial 的父目录）
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            output_dir = os.path.join(project_root, "crawler_data", current_date)
            os.makedirs(output_dir, exist_ok=True)  # 确保目录存在

            # 3. 生成文件名：{task_id}_{keyword}.xlsx
            # 从爬虫实例获取 keyword，如果没有则使用默认值
            # keyword = self.keyword if self.keyword else 'data'
            excel_filename = f"{self.task_id}_bsr.xlsx"  # 按需求的文件名格式

            # 4. 完整文件路径：根目录/crawler_output/当前日期/文件名
            excel_path = os.path.join(output_dir, excel_filename)

            # 5. 导出Excel
            df = pd.DataFrame(self._items)
            df.to_excel(excel_path, index=False, engine="openpyxl")
            spider.logger.info(f"Excel 导出完成: {excel_path}（共 {total} 条数据）")
            spider.excel_path = excel_path  # 存储路径供接口查询

        except Exception as e:
            spider.logger.error(f"Excel 导出失败: {str(e)}（taskid: {self.task_id}）")


class PriceTrendJsonPipeline:
    """收集所有 PriceTrendItem，在爬虫结束时整合成 JSON 文件"""

    def __init__(self, out_dir):
        self._price_items = []  # 存储所有价格趋势数据
        self._out_dir = out_dir
        self.task_id = None
        # self.keyword = None  # 从爬虫实例获取的 keyword

    @classmethod
    def from_crawler(cls, crawler):
        out_dir = crawler.settings.get("EXCEL_OUT_DIR", ".")
        os.makedirs(out_dir, exist_ok=True)
        return cls(out_dir)

    def process_item(self, item, spider):
        # 只处理 PriceTrendItem
        if isinstance(item, PriceTrendItem):
            if self.task_id is None:
                self.task_id = getattr(spider, 'task_id', None)
                if self.task_id is None:
                    spider.logger.warning("PriceTrendJsonPipeline: task_id 未设置，可能无法正确保存文件")
            
            item_dict = ItemAdapter(item).asdict()
            self._price_items.append(item_dict)
            spider.logger.info(f"收集价格趋势数据: ASIN={item_dict.get('asin')}, 已收集 {len(self._price_items)} 条")
        
        return item

    def close_spider(self, spider):
        spider.logger.info(f"PriceTrendJsonPipeline.close_spider: 开始处理，已收集 {len(self._price_items)} 条价格趋势数据")
        
        if not self._price_items:
            spider.logger.warning(f"没有收集到任何价格趋势数据（taskid: {self.task_id}）")
            return

        if self.task_id is None:
            spider.logger.error("PriceTrendJsonPipeline: task_id 为 None，无法保存文件")
            return

        try:
            # 1. 获取当前日期，格式为 YYYY-MM-DD
            current_date = datetime.datetime.now().strftime("%Y-%m-%d")
            
            # 2. 定义输出路径：根目录/crawler_output/当前日期
            # 获取项目根目录
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            output_dir = os.path.join(project_root, "crawler_data", current_date)
            os.makedirs(output_dir, exist_ok=True)  # 确保目录存在
            spider.logger.info(f"价格趋势 JSON 输出目录: {output_dir}")

            # 3. 整合数据格式: {'asin': {'price_trend': price_trend, 'times': times}}
            price_trend_dict = {}
            for item in self._price_items:
                asin = item.get('asin')
                if asin:
                    price_trend_dict[asin] = {
                        'price_trend': item.get('price_trend', []),
                        'times': item.get('times', [])
                    }

            # 4. 生成 JSON 文件名：{task_id}_bsr_price_trend.json
            json_filename = f"{self.task_id}_bsr_price_trend.json"
            json_path = os.path.join(output_dir, json_filename)

            # 5. 保存 JSON 文件
            spider.logger.info(f"正在保存价格趋势 JSON 文件: {json_path}")
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(price_trend_dict, f, ensure_ascii=False, indent=2)

            total = len(price_trend_dict)
            spider.logger.info(f"✅ 价格趋势 JSON 导出完成: {json_path}（共 {total} 条数据，taskid: {self.task_id}）")

        except Exception as e:
            spider.logger.error(f"❌ 价格趋势 JSON 导出失败: {str(e)}（taskid: {self.task_id}）")
            import traceback
            spider.logger.error(traceback.format_exc())
