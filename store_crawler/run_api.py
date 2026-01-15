import glob
import sys
import os
from typing import List
import datetime
import json

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from threading import Thread
import time
import uuid

from starlette.responses import FileResponse

# 添加项目根目录到 Python 路径，以便正确导入模块
# 获取项目根目录（bsr_crawler 的父目录）
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# from bsr_crawler.extract_theme_tokens import extract_expand_theme_tokens
from bsr_crawler.spiders.amazon_spider import AmazonSpider

# 导入 crawl-bsr.py 模块（文件名包含连字符，需要使用 importlib）
import importlib.util
crawl_bsr_path = os.path.join(os.path.dirname(__file__), "crawl-bsr.py")
spec = importlib.util.spec_from_file_location("crawl_bsr", crawl_bsr_path)
crawl_bsr_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crawl_bsr_module)
crawl_bsr_main = crawl_bsr_module.crawl_bsr_main
# from 自动处理主题下面所有商品数据.data_processor import process_data

# from theme_crawler.spiders.amazon_spider import AmazonSpider

# 初始化FastAPI应用
app = FastAPI(title="Amazon爬虫API服务")

# 存储爬虫任务状态（简单内存存储，生产环境可替换为Redis等）
spider_tasks = {}

CARRIERS = [
    "paper plates",
    "tablecloth",
    "backdrop",
    "card",
    'decorations'
]


# 请求参数模型
class SpiderRequest(BaseModel):
    masterKind: str # 大类目
    slaverKind: str # 小类目
    custom_url: str # 自定义url


# 修改：根据 taskid 查找对应的 Excel 文件（适配新路径和文件名）
def find_excel_by_taskid(task_id: str, out_dir: str = ".") -> str:
    # 1. 获取当前日期，格式为 YYYY-MM-DD
    current_date = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # 2. 获取项目根目录
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # 3. 构建文件路径：根目录/crawler_output/当前日期/
    output_dir = os.path.join(project_root, "crawler_data", current_date)
    
    # 4. 优先查找合并后的文件
    merged_file = os.path.join(output_dir, f"{task_id}_merged.xlsx")
    if os.path.exists(merged_file):
        return merged_file
    
    # 5. 如果没有合并文件，查找所有以 task_id 开头的文件
    pattern = os.path.join(output_dir, f"{task_id}_*.xlsx")
    files = glob.glob(pattern)
    if not files:
        return None
    # 按修改时间排序，取最新的（确保获取最新生成的文件）
    files.sort(key=os.path.getmtime, reverse=True)
    return files[0]

def merger_all_crawler_data(task_id: str):
    """
    合并当前任务下所有关键词的 Excel 文件到一个新表格
    :param task_id: 任务ID
    """
    try:
        # 1. 获取当前日期，格式为 YYYY-MM-DD
        current_date = datetime.datetime.now().strftime("%Y-%m-%d")
        
        # 2. 获取项目根目录（tutorial 的父目录）
        # run_api.py 在 tutorial 目录下，所以需要获取父目录
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        # 3. 构建文件路径：根目录/crawler_output/当前日期/
        output_dir = os.path.join(project_root, "crawler_data", current_date)
        
        # 4. 查找所有以 task_id 开头的 Excel 文件
        pattern = os.path.join(output_dir, f"{task_id}_*.xlsx")
        excel_files = glob.glob(pattern)
        
        # 排除已合并的文件（避免重复合并）
        excel_files = [f for f in excel_files if not f.endswith("_merged.xlsx")]
        
        if not excel_files:
            print(f"未找到任务 {task_id} 的 Excel 文件")
            return
        
        print(f"找到 {len(excel_files)} 个 Excel 文件，开始合并...")
        
        # 5. 读取所有 Excel 文件并合并
        dataframes = []
        for excel_file in excel_files:
            try:
                df = pd.read_excel(excel_file, engine='openpyxl')
                # 可选：添加来源文件列，标识数据来源
                # df['来源文件'] = os.path.basename(excel_file)
                dataframes.append(df)
                print(f"已读取: {os.path.basename(excel_file)} ({len(df)} 条数据)")
            except Exception as e:
                print(f"读取文件失败 {excel_file}: {str(e)}")
                continue
        
        if not dataframes:
            print("没有成功读取任何 Excel 文件")
            return
        
        # 6. 合并所有 DataFrame
        merged_df = pd.concat(dataframes, ignore_index=True)
        print(f"合并完成，共 {len(merged_df)} 条数据")
        
        # 7. 保存合并后的文件
        merged_filename = f"{task_id}_merged.xlsx"
        merged_path = os.path.join(output_dir, merged_filename)
        merged_df.to_excel(merged_path, index=False, engine='openpyxl')
        print(f"合并文件已保存: {merged_path}")
        
    except Exception as e:
        print(f"合并 Excel 文件时出错: {str(e)}")
        import traceback
        traceback.print_exc()

def merger_all_crawler_json(task_id: str):
    """
    合并当前任务下所有关键词的 JSON 文件到一个新文件
    :param task_id: 任务ID
    """
    try:
        # 1. 获取当前日期，格式为 YYYY-MM-DD
        current_date = datetime.datetime.now().strftime("%Y-%m-%d")
        
        # 2. 获取项目根目录（tutorial 的父目录）
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        # 3. 构建文件路径：根目录/crawler_output/当前日期/
        output_dir = os.path.join(project_root, "crawler_output", current_date)
        
        # 4. 查找所有以 task_id 开头且以 _price_trend.json 结尾的 JSON 文件
        pattern = os.path.join(output_dir, f"{task_id}_*_price_trend.json")
        json_files = glob.glob(pattern)
        
        # 排除已合并的文件（避免重复合并）
        json_files = [f for f in json_files if not f.endswith("_merged_price_trend.json")]
        
        if not json_files:
            print(f"未找到任务 {task_id} 的 JSON 文件")
            return
        
        print(f"找到 {len(json_files)} 个 JSON 文件，开始合并...")
        
        # 5. 读取所有 JSON 文件并合并
        merged_dict = {}
        for json_file in json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 合并字典，如果 asin 重复则保留最新的（后读取的覆盖先读取的）
                    merged_dict.update(data)
                    print(f"已读取: {os.path.basename(json_file)} ({len(data)} 条数据)")
            except Exception as e:
                print(f"读取文件失败 {json_file}: {str(e)}")
                continue
        
        if not merged_dict:
            print("没有成功读取任何 JSON 文件")
            return
        
        # 6. 保存合并后的文件
        merged_filename = f"{task_id}_merged_price_trend.json"
        merged_path = os.path.join(output_dir, merged_filename)
        with open(merged_path, 'w', encoding='utf-8') as f:
            json.dump(merged_dict, f, ensure_ascii=False, indent=2)
        
        print(f"合并完成，共 {len(merged_dict)} 条数据")
        print(f"合并文件已保存: {merged_path}")
        
    except Exception as e:
        print(f"合并 JSON 文件时出错: {str(e)}")
        import traceback
        traceback.print_exc()


def run_spider_in_thread(masterKind: str, slaverKind: str, task_id: str, custom_url: str, pages: int = None):
    try:
        # 防御：确保 task_id 已初始化
        if task_id not in spider_tasks:
            spider_tasks[task_id] = {
                "task_id": task_id,
                "masterKind": masterKind,
                "slaverKind": slaverKind,
                "custom_url": custom_url,
                "status": "pending",
                "start_time": time.time(),
                "end_time": None,
                "error": None,
            }

        spider_tasks[task_id]["status"] = "running"
        
        # 获取项目根目录
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        input_data_dir = os.path.join(project_root, "inputData")
        os.makedirs(input_data_dir, exist_ok=True)
        
        # 第一步：运行 crawl_bsr_main 爬虫
        print(f"[{task_id}] 开始运行 crawl_bsr_main 爬虫...")
        bsr_output_file = crawl_bsr_main(
            task_id=task_id,
            masterKind=masterKind,
            slaverKind=slaverKind,
            custom_url=custom_url,
            output_dir=input_data_dir,
        )
        print(f"[{task_id}] crawl_bsr_main 爬虫完成，生成文件: {bsr_output_file}")
        
        if not bsr_output_file or not os.path.exists(bsr_output_file):
            raise Exception(f"crawl_bsr_main 未生成文件或文件不存在: {bsr_output_file}")
        
        # 第二步：运行 scrapy 爬虫，传递生成的文件路径
        print(f"[{task_id}] 开始运行 scrapy 爬虫...")
        settings = get_project_settings()
        process = CrawlerProcess(settings)
        
        crawler_kwargs = {
            "task_id": task_id,
            "bsr_excel_path": bsr_output_file,  # 传递生成的文件路径
            "masterKind": masterKind,  # 传递大类目
            "slaverKind": slaverKind,  # 传递小类目（注意参数名大小写）
        }
        
        if pages:
            crawler_kwargs["all_pages"] = pages
        
        process.crawl(AmazonSpider, **crawler_kwargs)
        process.start()  # 启动串行爬虫，阻塞当前线程直到结束
        print(f'[{task_id}] scrapy 爬虫成功')
        
        # 第三步：合并数据
        # merger_all_crawler_data(task_id)
        # merger_all_crawler_json(task_id)

        # 爬虫完成后更新状态
        spider_tasks[task_id]["status"] = "completed"
        spider_tasks[task_id]["end_time"] = time.time()

    except Exception as e:
        spider_tasks[task_id]["status"] = "failed"
        spider_tasks[task_id]["error"] = str(e)
        spider_tasks[task_id]["end_time"] = time.time()
        import traceback
        print(f"[{task_id}] 错误: {str(e)}")
        traceback.print_exc()


# 启动爬虫的API接口
@app.post("/start-spider", response_model=dict, summary="爬取指定类目组合的bs榜单")
async def start_spider(request: SpiderRequest):
    # 生成唯一任务ID
    task_id = str(uuid.uuid4())

    # === 初始化任务状态 ===
    spider_tasks[task_id] = {
        "task_id": task_id,
        "masterKind": request.masterKind,
        "slaverKind": request.slaverKind,
        "custom_url": request.custom_url,
        "start_time": time.time(),
        "status": "pending",
        "end_time": None,
        "error": None,
    }

    # 在新线程中启动爬虫（避免阻塞FastAPI事件循环）
    thread = Thread(
        target=run_spider_in_thread,
        args=(
            request.masterKind,
            request.slaverKind,
            task_id,
            request.custom_url,
        ),
        daemon=True,
    )
    thread.start()

    return {
        "message": "爬虫已启动",
        "task_id": task_id,
        "status_url": f"/task-status/{task_id}",
        "download_url": f"/download/{task_id}",
    }


# 查询任务状态的API接口（补充文件路径信息）
@app.get("/task-status/{task_id}", response_model=dict)
async def get_task_status(task_id: str):
    if task_id not in spider_tasks:
        raise HTTPException(status_code=404, detail="任务ID不存在")

    task = spider_tasks[task_id]
    result = {
        "task_id": task_id,
        "masterKind": task.get("masterKind", ""),
        "slaverKind": task.get("slaverKind", ""),
        "status": task["status"],
        "start_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(task["start_time"])),
        "end_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(task["end_time"])) if task["end_time"] else None,
        "error": task.get("error")
    }

    # 若任务已完成，尝试获取文件路径并返回
    if task["status"] == "completed":
        try:
            settings = get_project_settings()
            excel_out_dir = settings.get("EXCEL_OUT_DIR", ".")
            excel_path = find_excel_by_taskid(task_id, excel_out_dir)
            if excel_path and os.path.exists(excel_path):
                result["file_exists"] = True
                result["download_url"] = f"/download/{task_id}"
            else:
                result["file_exists"] = False
        except Exception as e:
            result["file_check_error"] = str(e)

    return result


# 下载接口（适配新路径）
@app.get("/download/{task_id}")
async def download_by_taskid(task_id: str):
    if task_id not in spider_tasks:
        raise HTTPException(status_code=404, detail="任务ID不存在")

    task = spider_tasks[task_id]
    if task["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"任务未完成，当前状态：{task['status']}"
        )

    # 获取Excel输出根目录（从配置读取）
    settings = get_project_settings()
    excel_out_dir = settings.get("EXCEL_OUT_DIR", ".")

    # 查找文件（已适配output子文件夹和新文件名）
    excel_path = find_excel_by_taskid(task_id, excel_out_dir)
    if not excel_path or not os.path.exists(excel_path):
        raise HTTPException(
            status_code=404,
            detail="任务数据文件不存在（可能导出失败）"
        )

    # 返回文件下载
    return FileResponse(
        path=excel_path,
        filename=os.path.basename(excel_path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


if __name__ == "__main__":
    import uvicorn
    # 使用导入字符串以支持 reload 功能
    uvicorn.run("bsr_crawler.run_api:app", host="0.0.0.0", port=9999, reload=True)