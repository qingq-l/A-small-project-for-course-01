# JDsearch 中国电商数据说明

## 数据定位

JDsearch 是基于京东平台的公开研究数据集，包含真实用户查询、候选商品、点击、加购、关注、购买等交互，以及商品品牌、类目、店铺等匿名元数据。它更接近“中国电商平台真实行为数据”，但不是传统订单流水表，缺少单价、订单金额和每笔购买数量。

## 已保存样例

- `user_behavior_data_sample.txt`
- `product_meta_data_sample.txt`

完整数据需要按官方仓库说明通过 JD Cloud Disk 获取。

## 行为标签

官方样例中 `candidate_label_list` 使用数值表示交互程度：

| 标签 | 含义 |
| --- | --- |
| `0.0` | 无交互 |
| `1.0` | 点击 |
| `2.0` | 加购 |
| `3.0` | 购买 |

历史行为中常见类型：

| 类型 | 含义 |
| --- | --- |
| `ORD` | 购买 |
| `CLICK` | 点击 |
| `CART` | 加购 |
| `FLW` | 关注 |

## 对当前项目的适配建议

- 可用于展示“中国真实电商数据源”的扩展方向。
- 可将 `ORD` 或 `candidate_label=3.0` 视为购买行为，用于构造销量趋势。
- 可结合 `product_meta_data_sample.txt` 的类目和店铺字段做品类分析。
- 若要导入当前销售分析系统，需要补充或模拟 `unit_price`、`amount`、`quantity` 字段，或新增“行为分析模式”。

## 来源

GitHub: https://github.com/rucliujn/JDsearch
