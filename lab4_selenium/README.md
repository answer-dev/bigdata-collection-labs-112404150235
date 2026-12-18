# 实验四：Selenium与Edge动态网页爬取

本实验选择①百度自动检索和②软科2025中国大学主榜鼠标翻页，不执行第三项个人账号登录。

## 运行环境

实测Python 3.13.9、Selenium 4.55.0、Edge及msedgedriver 159.0.4402.55。代码使用Selenium 4的Service、By、ActionChains和WebDriverWait。

```powershell
python -m pip install -r requirements.txt
python baidu_search.py
python shanghai_ranking.py
```

运行使用独立的临时Edge配置，不读取个人账号、Cookie或密码；结束时自动关闭本次浏览器。

## 驱动

默认由Selenium Manager识别本机Edge并下载匹配驱动，缓存放在本目录`.work/selenium-cache`。首次运行需要能够访问官方驱动下载站。若已手动下载匹配驱动，可以配置：

```powershell
$env:EDGE_DRIVER = 'D:\你自己的路径\msedgedriver.exe'
```

不要照搬教师模板中的驱动路径。浏览器和驱动的实际版本、路径会记录在运行日志中，驱动二进制不提交到GitHub。

浏览器默认使用系统网络；如本机已有可用代理，可选设置`EDGE_PROXY`为其地址。该参数只影响本次独立Edge，不修改Windows全局代理。代码不忽略证书错误，不自动处理验证码。

## 百度检索

默认关键词为“大数据采集与处理”，也可以修改关键词或使用无界面浏览器：

```powershell
python baidu_search.py --keyword 'Python Selenium' --headless
```

先等页面初始化，再按ID定位可见输入框：旧页面为`kw`，新版首页为`chat-textarea`。自动输入并点击正常检索按钮，提取当前结果页普通结果卡片的标题、展示链接及摘要。不会访问每条搜索结果的目标站点；展示链接可能是百度中转地址，不能称为最终目标地址。

成功时生成`output/baidu_results.csv`，字段为关键词、序号、标题、展示链接、摘要。结果受搜索引擎内容变化影响。

**本机实测：已输入并提交，但百度随后展示安全验证码，因此未获得搜索结果CSV。用户已选择在报告中如实记录受阻，不继续验证码操作。**程序失败时返回退出码1，保留真实失败页面截图和HTML，不能将首页、验证码或空文件当作检索成功结果。

## 软科鼠标翻页

目标为<https://www.shanghairanking.cn/rankings/bcur/2025>的中国大学排名主榜。程序逐页使用Selenium读取DOM，通过ActionChains移动鼠标并点击下一页，用显式等待检查页码和首所学校都发生变化；尚无变化时只有限重试三次。不会用直接请求后台数据来替代鼠标翻页。

```powershell
python shanghai_ranking.py --headless
python shanghai_ranking.py --max-pages 2 --headless
```

第二条仅用于调试，始终标为部分结果。`--keep-open`可在任务完成后等待Enter再关闭浏览器。

全榜正常完成且条数与页面显示学校总数一致时，保存`output/ranking_2025.csv`；中途失败或指定页数上限时，保存`output/ranking_2025_partial.csv`，不能称为全量成功。字段包括排名、学校名称、省市、类型、总分、指标名称、指标值和来源页码。排名保留字符串，以支持并列或排名区间。

**本机最终实测：页面显示589所，已读到第1页30所。三次鼠标点击及条件等待后，页码与学校内容仍未变化，程序以退出码1结束。仅保留30条部分结果，不声称已完成20页全量翻页。**运行中观察到前端脚本初始化超时及间歇连接关闭；获取到表格不等于翻页功能已经可用。

## 日志与验证

`evidence/baidu_run.json`、`evidence/ranking_run.json`记录**最近一次**运行的状态、开始结束时间、耗时和有效记录数；排名还记录逐页条数、首末学校及是否完整。`evidence/*.txt`为相应控制台记录。网页图片由WebDriver原生截图获得。

CSV以`utf-8-sig`和`newline=''`写入，先回读逐项比较，通过后才替换输出文件。失败不会删除以前的结果，因此再次运行后要以最近日志判断本次状态，不能仅凭目录中已有CSV就认定本次成功。初始表格存在并不等于翻页脚本已经可用，必须核对页码和内容变化。

报告中“登录代码/登录成功网页”对应已选任务的打开访问与检索，不声称登录了任何个人账号。代码截图取自最终源文件，单独注明源文件和行号；文件预览取自实际CSV，不生成虚构排名。
