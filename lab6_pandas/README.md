# 实验六：药品销售数据处理

周详，112404150235，软件124。Python 3.13.9，pandas 2.3.3。

## 运行

先自行取得老师提供的药品销售CSV。原始订单与购买人编号不上传仓库。

```powershell
python -m pip install -r requirements.txt
python lab6_drug_sales.py --input "D:/cxdownload/药品销售数据(2).csv"
```

其他电脑请替换成自己的路径，或在脚本旁创建data目录，将文件命名为“药品销售数据.csv”，然后运行：

```powershell
python lab6_drug_sales.py
```

默认使用utf-8-sig读取；其他文件可通过--encoding指定编码，通过--output指定结果目录。

## 四项要求

1. read_csv读取，dropna删除任一字段缺失的整行，iloc[0]访问清洗后第一笔；不额外去重。
2. 实收金额的max、min、mean、sum和var；方差使用ddof=1，即样本方差。
3. apply、lambda、axis=1计算单价=应收金额/销售数量、折扣=实收金额/应收金额。折扣为比例，0.8表示八折。
4. groupby按商品名称汇总销售数量，再按总销量降序稳定排序。

计算均在同一份删除缺失行后的数据上进行；除数为0、关键字段缺失或数值异常时明确报错。保留原日期及标识字段，不改动源文件。

## 输出

- output/cleaned_sales.csv：原字段加单价、折扣。
- output/receipt_statistics.csv：五项实收金额统计。
- output/sales_by_product.csv：所有商品的总销量排名。
- output/run_summary.json：输入摘要、清洗数量、统计和验证状态。
- evidence/run_log.txt：四项要求的实际控制台记录。

CSV为UTF-8 BOM，保存前后回读核对；检查分组销量与总销量一致。显示的小数可能四舍五入，文件保存计算精度。仓库仅含源码、说明、依赖及忽略配置；请使用课程CSV复现。

## 课程数据实测

6536条原始记录删除3条缺失记录后保留6533条；新增单价和折扣后9列。实收金额最大2650、最小0.03、均值约46.757871、和305469.17、样本方差约6548.292386。按商品名称分为88组，总销量15663，首名“苯磺酸氨氯地平片(安内真)”销量1773。

已用Decimal及statistics独立核算统计，复算全部6533条新增值，对全部88组销量核对，均通过。缺列、非数字金额、零除数的临时样例均被明确拒绝。这些结果仅对应课程提供的数据；换用其他文件应查看本次run_summary.json。
