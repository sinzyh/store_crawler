BOT_NAME = "store_crawler"
LOG_LEVEL = "INFO"

SPIDER_MODULES = ["store_crawler.spiders"]
NEWSPIDER_MODULE = "store_crawler.spiders"

ROBOTSTXT_OBEY = False
EXCEL_OUT_DIR = "../../crawler_output"  # 相对路径，会在项目根目录创建该文件夹

DOWNLOADER_MIDDLEWARES = {
    "store_crawler.middlewares.RandomUserAgentMiddleware": 400
}

ITEM_PIPELINES = {
    "store_crawler.pipelines.ExcelPipeline": 400,
    "store_crawler.pipelines.PriceTrendJsonPipeline": 500,
}

# ITEM_PIPELINES = {
#     # 启用我们的ExcelPipeline（优先级300）
#     "tutorial.spiders.pipelines.AmazonExcelPipeline": 300,
# }





# ---------- 你的配置（请按需修改） ----------
# MySQL
# MYSQL_ENABLED = True
# MYSQL_HOST = "localhost"
# MYSQL_PORT = 3306
# MYSQL_USER = "root"
# MYSQL_PASSWORD = "root"
# MYSQL_DB = "keywords"
# MYSQL_CHARSET = "utf8mb4"
# MYSQL_TABLE = "keyword"

# Excel 输出目录
EXCEL_OUT_DIR = "."

# SellerSprite 登录使用的账号池（示例为你提供的两条；真实环境建议用环境变量）
SELLERSPRITE_ACCOUNTS = [
    {
        "noNeedAutoLogin": "1",
        "password": "b95d511d2b79985b5395cd864945455f",
        "email": "Hzsheji001",
        "autoLogin": "Y",
        "salt": "96a166ce9bc79faff60fd516dc1c53e8",
    },
    {
        "noNeedAutoLogin": "1",
        "password": "3f7dcd17059695314a6ad332e9559695",
        "email": "Hzsheji005",
        "autoLogin": "Y",
        "salt": "5a109259d7720a4db3e695d166d20c34",
    },
]

# SellerSprite 站点 Cookie（登录后会与这些合并）
SELLERSPRITE_BASE_COOKIE = {
    "ecookie": "ocgeZN4DPSMUEq53_CN",
    "current_guest": "UaO4zetePI9e_250528-173615",
    "_gcl_au": "1.1.1038450670.1748423271",
    "_ga": "GA1.1.1412125637.1748423271",
    "MEIQIA_TRACK_ID": "2xiaJGGldNQfYbgrnnpQ5ks25MQ",
    "MEIQIA_VISIT_ID": "2xiaJFVLDQvicnsomDQNaUHab6R",
    "9107d5ac25003c252e2b": "8c68ce267efd73d0252c073c8da584de",
    "_fp": "11d9fd6266b827eb6030fa510335c855",
    "k_size": "50",
    "p_c_size": "50",
    "Hm_lvt_e0dfc78949a2d7c553713cb5c573a486": "1748423271,1748480546",
    "HMACCOUNT": "0A13264680C8C95D",
    "fa4c6ad2dca21d99e1c9": "3bf79ec7dcd954a85c95da63e5285d43",
    "Hm_lpvt_e0dfc78949a2d7c553713cb5c573a486": "1748511412",
    "_ga_CN0F80S6GL": "GS2.1.s1748504895$o8$g1$t1748511411$j57$l0$h0",
    "_gaf_fp": "6bbb2d97a853a91befc620cf2f5462a6",
    "_ga_38NCVF2XST": "GS2.1.s1748504895$o8$g1$t1748511483$j60$l0$h722538593",
    "JSESSIONID": "1077D49BD51EE9FE490E4A0C9887757D",
}

# 其它
DOWNLOAD_TIMEOUT = 30
RETRY_TIMES = 2


