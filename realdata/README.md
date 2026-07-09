# realdata 数据目录

本目录用于存放项目测试可用的公开真实数据或真实平台公开样例。由于个人店铺/中小店铺的原始订单明细通常包含客户、地址、联系方式、订单号等敏感信息，项目优先使用公开、匿名、可说明来源的数据集。

## 已落地文件

### 1. UCI Online Retail

路径：`realdata/online-retail-uci/`

这是一个英国线上零售商在 2010-12-01 至 2011-12-09 期间的真实交易流水数据，字段包含订单号、商品编码、商品描述、数量、交易时间、单价、客户编号和国家。它不是中国数据，但最适合当前系统测试“商品、销量、单价、销售额、时间趋势、Top 商品”等功能。

文件：

- `online-retail-uci.zip`：原始下载压缩包。
- `online-retail-uci/Online Retail.xlsx`：完整原始 Excel，约 54 万行。
- `online-retail-uci/sample_1000.csv`：原始字段前 1000 行预览样本。
- `online-retail-uci/project_ready_sample_5000.csv`：已适配当前项目字段的 5000 行样本，可直接在数据管理页上传测试。
- `online-retail-uci/demo_field_mapping_variant.csv`：120 行异构字段演示文件，保留 `order_time / item_title / units_sold / unit_price / market` 字段，用于演示自动映射、销售额派生、缺失品类兜底，以及小文件切换导入后的历史复盘场景。
- `online-retail-uci/metadata.json`：行数、字段、时间范围等元数据。

项目字段映射建议：

| 项目字段 | `project_ready_sample_5000.csv` 字段 |
| --- | --- |
| 日期 | `date` |
| 商品名称 | `product_name` |
| 品类 | `category` |
| 销量 | `quantity` |
| 销售额 | `amount` |
| 单价 | `unit_price` |

说明：原始 UCI 数据没有商品品类字段，`project_ready_sample_5000.csv` 中的 `category` 是根据商品描述关键词做的轻量归类，便于项目看板和对话分析测试。原始数据未被覆盖。

来源：https://archive.ics.uci.edu/dataset/352/online+retail

### 2. JDsearch 中国电商公开样例

路径：`realdata/jdsearch-cn/`

JDsearch 是来自京东平台的公开研究数据集，包含真实搜索、点击、加购、关注、购买等交互类型，以及商品多级类目、品牌、店铺等匿名元数据。它优先满足“中国平台真实数据”这一要求，但完整数据需要通过 JD Cloud Disk 登录获取；当前目录已保存 GitHub 仓库中的公开样例文件。

文件：

- `jdsearch-cn/user_behavior_data_sample.txt`：用户行为样例，包含搜索、候选商品、行为标签、历史交互序列等字段。
- `jdsearch-cn/product_meta_data_sample.txt`：商品元数据样例，包含商品、品牌、多级品类和店铺匿名 ID。
- `jdsearch-cn/README.md`：字段说明和适配建议。

来源：https://github.com/rucliujn/JDsearch

## 后续可选数据源

- 淘宝用户购物行为数据集（阿里天池）：中国平台数据，通常包含用户、商品、类目、行为类型、时间戳，适合测试购买/浏览/加购趋势，但一般没有单价和订单金额，下载需要登录天池。
- Olist Brazilian E-Commerce：订单、商品、品类、价格、物流字段较完整，但不是中国数据，且通常需要 Kaggle 账号。

## 推荐使用顺序

1. 日常联调：上传 `realdata/online-retail-uci/project_ready_sample_5000.csv`。
2. 大数据量测试：上传 `realdata/online-retail-uci/Online Retail.xlsx`，并手动处理或接受缺少品类字段的问题。
3. 中国真实平台展示：引用 `realdata/jdsearch-cn/` 样例和官方下载说明，适合作为答辩中的“真实中国电商数据扩展方向”。
