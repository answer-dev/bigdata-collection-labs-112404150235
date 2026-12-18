"""实验四共用的独立Edge、真实运行记录和CSV回读验证。"""
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import csv
import json
import os
import tempfile
import time

from selenium import webdriver
from selenium.webdriver.edge.service import Service

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT/'output'
EVIDENCE = ROOT/'evidence'


def prepare():
    OUTPUT.mkdir(exist_ok=True)
    EVIDENCE.mkdir(exist_ok=True)
    (ROOT/'.work').mkdir(exist_ok=True)


@contextmanager
def edge_browser(headless=False):
    """使用独立临时配置，不读取个人浏览器账户、Cookie或密码。"""
    prepare()
    os.environ.setdefault('SE_CACHE_PATH', str(ROOT/'.work/selenium-cache'))
    os.environ.setdefault('SE_AVOID_STATS', 'true')
    with tempfile.TemporaryDirectory(prefix='edge-',dir=ROOT/'.work',ignore_cleanup_errors=True) as profile:
        options = webdriver.EdgeOptions()
        options.add_argument('--no-first-run')
        options.add_argument('--window-size=1600,1100')
        options.add_argument('--force-device-scale-factor=1')
        options.add_argument('--user-data-dir='+profile)
        # 两个脚本均显式等待所需元素。第三方慢资源不应阻塞整页导航。
        options.page_load_strategy = 'none'
        # 可选复用已有网络代理，不修改Windows的全局代理设置。
        proxy=os.getenv('EDGE_PROXY')
        if proxy:
            options.add_argument('--proxy-server='+proxy)
        if headless:
            options.add_argument('--headless=new')
        path = os.getenv('EDGE_DRIVER')
        service = Service(executable_path=path) if path else Service()
        driver = webdriver.Edge(service=service, options=options)
        driver.set_page_load_timeout(35)
        try:
            yield driver
        finally:
            driver.quit()


def save_csv(path, fields, rows):
    """先写临时文件并回读验证，再替换指定结果文件。"""
    if not rows:
        raise ValueError('没有有效数据，拒绝生成成功结果CSV')
    path = Path(path)
    temporary = path.with_suffix(path.suffix+'.tmp')
    with temporary.open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(fields)
        writer.writerows(rows)
    with temporary.open(encoding='utf-8-sig',newline='') as file:
        saved=list(csv.reader(file))
    expected=[list(fields)]+[[str(v) for v in row] for row in rows]
    if saved != expected:
        raise ValueError('CSV回读与本次解析数据不一致')
    temporary.replace(path)


class RunLog:
    def __init__(self,name):
        prepare()
        self.name=name
        self.started=datetime.now().astimezone().isoformat(timespec='seconds')
        self.clock=time.perf_counter()
        self.lines=[]
        self.details={}
        self.say('开始时间：',self.started)

    def say(self,*parts):
        text=' '.join(str(p) for p in parts)
        print(text,flush=True)
        self.lines.append(text)

    def browser(self,driver):
        self.details['edge_version']=driver.capabilities.get('browserVersion')
        self.details['driver_path']=driver.service.path
        self.say('Edge版本：',self.details['edge_version'])
        self.say('驱动：',self.details['driver_path'])

    def finish(self,status,error=None):
        self.details.update(started=self.started,
                            ended=datetime.now().astimezone().isoformat(timespec='seconds'),
                            elapsed_seconds=round(time.perf_counter()-self.clock,3),status=status)
        if error is not None:self.details['error']=str(error)
        self.say('结束状态：',status,'耗时秒：',self.details['elapsed_seconds'])
        (EVIDENCE/(self.name+'.txt')).write_text('\n'.join(self.lines)+'\n',encoding='utf-8')
        (EVIDENCE/(self.name+'.json')).write_text(json.dumps(self.details,ensure_ascii=False,indent=2),encoding='utf-8')


def screenshot(driver,name):
    path=EVIDENCE/(name+'.png')
    if not driver.save_screenshot(str(path)):
        raise OSError('浏览器截图失败：'+str(path))
    return path


def reject_verification(driver):
    title=driver.title
    if any(value in title for value in ('安全验证','访问验证','百度安全验证','Privacy error')):
        raise ValueError('浏览器显示验证或连接错误页，请正常处理后重试；未自动绕过验证')
