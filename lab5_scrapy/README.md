# 实验五：Scrapy框架实践

周详，112404150235，软件124。Python 3.13.9，Scrapy 2.13.3。

在含 scrapy.cfg 的本目录打开终端：

```powershell
python -m pip install -r requirements.txt
python -m scrapy list
python -m scrapy crawl shell
python -m scrapy crawl tangshi
```

默认结果在本目录上一级 output 文件夹。限量验证可指定单独输出：

```powershell
python -m scrapy crawl tangshi -a max_poems=3 -s OUTPUT_DIR=output/smoke
```

不提供 max_poems 才遍历索引全部唯一详情链接。

## 来源、范围与结果

- 房源教学快照：http://www.bspider.top/fangke/pg1/ 。仅采第一页，按楼盘名称与地址组合去重；汇总保留原始条数和重复数。不代表网站标称全部房源，也不是实时行情。ShellsItem字段为 house、address、price；价格保留单位和“价格待定”等原文。
- 唐诗教学快照：http://www.bspider.top/gushiwen/ts/ 。字段 title、author、dynasty、category、content、url。按详情URL去重，只读作品编号对应的正文，排除推荐和译注。条数按实际索引统计，不强制设为300。

Pipeline写入UTF-8 BOM CSV并回读验证。当前范围完成时为shell.csv、tangshi.csv；未完成文件名含_partial。*_summary.json记录范围、数量、状态和统计。进程退出正常不等于采集完整，须检查complete_for_scope、saved_count。限速、有限重试、遵守robots.txt，不绕过验证码。

## 结构与调试

spiders/shell.py、tangshi.py负责请求和XPath；items.py声明字段；pipelines.py存储核对；settings.py配置Pipeline及限速。

`Spider not found`属于加载阶段：确认当前目录含scrapy.cfg，运行scrapy list，crawl后的名称与类内name一致。请求失败、XPath为空属于下载或解析阶段，应检查状态、页面与定位范围。相对XPath从当前房源节点或主诗文容器提取，避免跨条目错配。

如网络需要代理，请配置本机环境变量；不要将代理账号、口令等写入源码。

## 2026-12-18 实测

房源第一页原始10条，按名称与地址去重保存9条，其中2条价格待定；全部字段对照源页一致。唐诗索引7类、320个唯一详情链接，保存320条，失败0条，结果URL集合与索引完全一致。两个CSV回读通过，抽查3篇详情标题和正文一致。此记录仅表示当次运行，后续网页变化应重新核对汇总。
