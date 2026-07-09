# UCI Online Retail 数据说明

## 数据定位

真实线上零售交易流水，适合测试当前项目的销售额统计、销量排行、趋势分析、异常检测、导入预览和报告导出。

## 文件清单

- `Online Retail.xlsx`：完整原始数据，541909 行。
- `sample_1000.csv`：原始字段预览样本，前 1000 行。
- `project_ready_sample_5000.csv`：项目适配样本，5000 行。
- `metadata.json`：数据范围和字段摘要。

## 原始字段

| 字段 | 含义 |
| --- | --- |
| `InvoiceNo` | 订单/发票号 |
| `StockCode` | 商品编码 |
| `Description` | 商品描述 |
| `Quantity` | 数量 |
| `InvoiceDate` | 交易时间 |
| `UnitPrice` | 单价 |
| `CustomerID` | 匿名客户编号 |
| `Country` | 国家 |
| `Amount` | 本地生成字段，`Quantity * UnitPrice` |

## 项目适配字段

`project_ready_sample_5000.csv` 已转换为：

| 字段 | 含义 |
| --- | --- |
| `date` | 日期 |
| `product_name` | 商品名称 |
| `category` | 轻量归类品类 |
| `quantity` | 销量 |
| `amount` | 销售额 |
| `unit_price` | 单价 |
| `source_order_id` | 原始订单号 |
| `stock_code` | 原始商品编码 |

`category` 来自关键词规则归类，仅用于项目测试，不代表原数据官方品类。

## 来源

UCI Machine Learning Repository: https://archive.ics.uci.edu/dataset/352/online+retail
