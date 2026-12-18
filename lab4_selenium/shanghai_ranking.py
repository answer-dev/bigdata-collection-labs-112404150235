"""Selenium+Edge：ActionChains点击下一页，采集软科2025中国大学主榜。"""
import argparse
import re
import time
import traceback

from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException

from browser_common import EVIDENCE, OUTPUT, RunLog, edge_browser, reject_verification, save_csv, screenshot

URL='https://www.shanghairanking.cn/rankings/bcur/2025'
FIELDS=['排名','学校名称','省市','类型','总分','指标名称','指标值','来源页码']


def current_page(driver):
    active=driver.find_element(By.CSS_SELECTOR,'.ant-pagination-item-active')
    return int(active.text.strip())


def read_page(driver,page):
    headings=driver.find_elements(By.CSS_SELECTOR,'thead th')
    if len(headings)!=6:raise ValueError('排名表列数变化')
    indicators=headings[-1].find_elements(By.CSS_SELECTOR,'input')
    indicator=(indicators[0].get_attribute('value') if indicators else headings[-1].text).strip()
    if not indicator:raise ValueError('当前指标名称为空')
    rows=[]
    for element in driver.find_elements(By.CSS_SELECTOR,'tbody tr'):
        cells=element.find_elements(By.CSS_SELECTOR,'td')
        if len(cells)!=6:raise ValueError('排名表数据行结构变化')
        name=element.find_element(By.CSS_SELECTOR,'.name-cn').text.strip()
        values=[cell.text.strip() for cell in cells]
        if not name or not values[0] or not values[4]:raise ValueError('学校名称、排名或总分为空')
        rows.append([values[0],name,values[2],values[3],values[4],indicator,values[5],str(page)])
    if not rows:raise ValueError('当前页无有效学校记录')
    return rows


def first_key(driver):
    elements=driver.find_elements(By.CSS_SELECTOR,'tbody tr .name-cn')
    return elements[0].text.strip() if elements else ''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--headless',action='store_true')
    parser.add_argument('--keep-open',action='store_true')
    parser.add_argument('--max-pages',type=int,help='调试用；输出明确标为partial')
    args=parser.parse_args()
    if args.max_pages is not None and args.max_pages<1:parser.error('--max-pages必须为正数')
    log=RunLog('ranking_run')
    collected=[]
    pages=[]
    seen=set()
    expected=None
    try:
        with edge_browser(args.headless) as driver:
            log.browser(driver)
            try:
                driver.get(URL)
                wait=WebDriverWait(driver,45)
                wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR,'tbody tr .name-cn')))
                reject_verification(driver)
                if '/rankings/bcur/2025' not in driver.current_url or '2025' not in driver.title:
                    raise ValueError('浏览器未停留在2025主榜页面')
                body=driver.find_element(By.TAG_NAME,'body').text
                total_match=re.search(r'共\s*(\d+)\s*所学校',body)
                if not total_match:raise ValueError('未识别页面显示的总学校数')
                expected=int(total_match.group(1))
                if current_page(driver)!=1:raise ValueError('初始页不是第1页')
                log.say('来源：',URL,'页面总数：',expected,'所')
                last=False
                while True:
                    page=current_page(driver)
                    if page!=len(pages)+1:raise ValueError('翻页页码不连续')
                    rows=read_page(driver,page)
                    for row in rows:
                        key=tuple(row[:2])
                        if key in seen:raise ValueError('检测到页间重复记录，停止以免误存')
                        seen.add(key)
                    collected.extend(rows)
                    pages.append({'page':page,'records':len(rows),'first_school':rows[0][1],'last_school':rows[-1][1]})
                    log.say(f'第{page}页：{len(rows)}条，{rows[0][1]} → {rows[-1][1]}，累计{len(collected)}条')
                    if page in (1,2):
                        driver.execute_script('arguments[0].scrollIntoView({block:"start"});',driver.find_element(By.CSS_SELECTOR,'thead'))
                        screenshot(driver,f'ranking_page_{page:02d}')
                    next_button=driver.find_element(By.CSS_SELECTOR,'.ant-pagination-next')
                    last='ant-pagination-disabled' in (next_button.get_attribute('class') or '') or next_button.get_attribute('aria-disabled')=='true'
                    if last:break
                    if args.max_pages and len(pages)>=args.max_pages:break
                    old_first=rows[0][1]
                    driver.execute_script('arguments[0].scrollIntoView({block:"center"});',next_button)
                    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR,'.ant-pagination-next')))
                    # 静态表格可能先于交互脚本出现。按真实页码变化验证点击，
                    # 未变化时有限重试，避免依赖框架的私有初始化变量。
                    for attempt in range(1,4):
                        if current_page(driver)==page+1 and first_key(driver) not in ('',old_first):
                            break
                        if current_page(driver)!=page:raise ValueError('重试前页码出现意外跳跃')
                        next_button=driver.find_element(By.CSS_SELECTOR,'.ant-pagination-next')
                        driver.execute_script('arguments[0].scrollIntoView({block:"center"});',next_button)
                        ActionChains(driver).move_to_element(next_button).pause(0.2).click().perform()
                        try:
                            WebDriverWait(driver,18).until(lambda d:current_page(d)==page+1 and first_key(d) not in ('',old_first))
                            break
                        except TimeoutException:
                            log.say('点击下一页后尚无数据变化，第',attempt,'次等待结束')
                            if attempt==3:raise
                    time.sleep(0.8)  # 适度翻页间隔；页面变化由上面的显式等待确认。
                complete=last and len(collected)==expected and args.max_pages is None
                if last and len(collected)!=expected:raise ValueError('最后一页汇总数与页面总数不一致')
                driver.execute_script('arguments[0].scrollIntoView({block:"start"});',driver.find_element(By.CSS_SELECTOR,'thead'))
                screenshot(driver,'ranking_last_page' if last else 'ranking_partial_page')
                if last:
                    driver.execute_script('arguments[0].scrollIntoView({block:"end"});',driver.find_element(By.CSS_SELECTOR,'.ant-pagination'))
                    screenshot(driver,'ranking_last_pagination')
                (EVIDENCE/'ranking_last_page.html').write_text(driver.page_source,encoding='utf-8')
                path=OUTPUT/('ranking_2025.csv' if complete else 'ranking_2025_partial.csv')
                save_csv(path,FIELDS,collected)
                log.details.update(expected=expected,records=len(collected),pages=pages,complete=complete,output=str(path))
                log.say('全量核对：',complete,'页数：',len(pages),'条数：',len(collected))
                log.say('CSV回读检查通过：',path)
                if args.keep_open:input('按Enter关闭本次独立Edge：')
            except Exception:
                try:
                    screenshot(driver,'ranking_failure')
                    (EVIDENCE/'ranking_failure.html').write_text(driver.page_source,encoding='utf-8')
                except Exception as capture_error:
                    log.say('失败页面截图不可用：',type(capture_error).__name__)
                raise
        log.finish('success' if complete else 'partial')
    except Exception as error:
        log.details['traceback']=traceback.format_exc()
        if collected:
            save_csv(OUTPUT/'ranking_2025_partial.csv',FIELDS,collected)
        log.details.update(records=len(collected),pages=pages,complete=False,expected=expected)
        if collected:log.details['output']=str(OUTPUT/'ranking_2025_partial.csv')
        log.say('排名任务未完整完成：',type(error).__name__,str(error)[:700])
        log.finish('failed',error)
        raise SystemExit(1)


if __name__=='__main__':main()
