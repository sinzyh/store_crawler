from scrapy import cmdline


name = 'store_crawler'
cmd = 'scrapy crawl {0}'.format(name)
cmdline.execute(cmd.split())