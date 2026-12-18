"""Selenium+Edge：实际输入百度关键词，提取当前结果页并保存CSV。"""
import argparse
import traceback
from urllib.parse import urlsplit

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from browser_common import EVIDENCE, OUTPUT, RunLog, edge_browser, reject_verification, save_csv, screenshot

FIELDS=['关键词','序号','标题','展示链接','摘要']


def visible_input(driver):
    # 百度新版首页使用chat-textarea，旧版及结果页通常使用kw。
    for element_id in ('kw','chat-textarea'):
        for element in driver.find_elements(By.ID,element_id):
            if element.is_displayed() and element.is_enabled():
                return element
    return False


def parse_results(driver,keyword):
    rows,seen=[],set()
    for card in driver.find_elements(By.CSS_SELECTOR,'#content_left > div'):
        # 只取普通搜索结果卡片，不读取热榜、AI回答或广告卡片。
        classes=(card.get_attribute('class') or '').split()
        if 'result' not in classes and 'result-op' not in classes:
            continue
        if card.get_attribute('data-tuiguang') is not None:
            continue
        links=card.find_elements(By.CSS_SELECTOR,'h3 a')
        if not links or not links[0].is_displayed():continue
        title=' '.join(links[0].text.split())
        href=links[0].get_attribute('href') or ''
        parts=urlsplit(href)
        if not title or parts.scheme not in ('http','https') or not parts.netloc:continue
        key=(title,href)
        if key in seen:continue
        seen.add(key)
        summary=' '.join(card.text.split())
        if summary.startswith(title):summary=summary[len(title):].strip()
        rows.append([keyword,str(len(rows)+1),title,href,summary])
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keyword',default='大数据采集与处理')
    parser.add_argument('--headless',action='store_true')
    parser.add_argument('--keep-open',action='store_true')
    args=parser.parse_args()
    log=RunLog('baidu_run')
    log.details['keyword']=args.keyword
    try:
        with edge_browser(args.headless) as driver:
            log.browser(driver)
            try:
                driver.get('https://www.baidu.com/')
                wait=WebDriverWait(driver,65)
                # 首页的搜索框可能先于事件处理脚本出现，不能只等它可见。
                wait.until(lambda d:d.execute_script('return document.readyState')=='complete')
                input_box=wait.until(visible_input)
                reject_verification(driver)
                screenshot(driver,'baidu_home')
                log.say('实际输入框id：',input_box.get_attribute('id'))
                input_box.clear()
                input_box.send_keys(args.keyword)
                screenshot(driver,'baidu_input')
                button_id='chat-submit-button' if input_box.get_attribute('id')=='chat-textarea' else 'su'
                wait.until(EC.element_to_be_clickable((By.ID,button_id))).click()
                wait.until(lambda d: 'wd=' in d.current_url or '安全验证' in d.title)
                reject_verification(driver)
                def results_ready(d):
                    reject_verification(d)
                    return d.find_elements(By.CSS_SELECTOR,'#content_left h3 a')
                wait.until(results_ready)
                rows=wait.until(lambda d:parse_results(d,args.keyword))
                reject_verification(driver)
                screenshot(driver,'baidu_results')
                (EVIDENCE/'baidu_result_page.html').write_text(driver.page_source,encoding='utf-8')
                path=OUTPUT/'baidu_results.csv'
                save_csv(path,FIELDS,rows)
                log.details.update(keyword=args.keyword,records=len(rows),page_url=driver.current_url,output=str(path))
                log.say('关键词：',args.keyword,'有效结果：',len(rows),'条（当前结果页）')
                for row in rows[:5]:log.say(row[1]+'.',row[2])
                log.say('CSV回读检查通过：',path)
                if args.keep_open:input('按Enter关闭本次独立Edge：')
            except Exception:
                screenshot(driver,'baidu_failure')
                (EVIDENCE/'baidu_failure.html').write_text(driver.page_source,encoding='utf-8')
                raise
        log.finish('success')
    except Exception as error:
        log.details['traceback']=traceback.format_exc()
        log.say('百度任务失败：',type(error).__name__,str(error)[:700])
        log.finish('failed',error)
        raise SystemExit(1)


if __name__=='__main__':main()
