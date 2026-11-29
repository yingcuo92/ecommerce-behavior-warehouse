# 电商行为数据画像

生成时间：2026-11-29T13:46:49+08:00

本报告由 `scripts/profile_events.py` 自动生成，用于在建模前确认数据规模、业务含义和主要质量问题。

## 数据文件

| 文件 | 大小（字节） | 物理行数（含表头） | 字段 |
|---|---:|---:|---|
| events.csv | 94,237,913 | 2,756,102 | timestamp, visitorid, event, itemid, transactionid |
| category_tree.csv | 14,454 | 1,670 | categoryid, parentid |
| item_properties_part1.csv | 484,315,749 | 11,000,000 | timestamp, itemid, property, value |
| item_properties_part2.csv | 408,929,907 | 9,275,904 | timestamp, itemid, property, value |

> 物理行数按换行符统计。`events.csv` 和 `category_tree.csv` 的数据行数经过 CSV 解析确认。

## events.csv 总体情况

- 数据行数：2,756,101
- 不同用户数：1,407,580
- 不同商品数：235,061
- 不同交易号数：17,672
- 时间范围（北京时间）：2015-05-03T11:00:04.384000+08:00 至 2015-09-18T10:59:47.788000+08:00
- 时间跨度：约 138.0 天
- 完全相同业务键的重复行：460
- 文件 SHA-256：`3745aa83238b1e6d44d8fda209807899f420084398f94ddf745f3cbcfecbf9e7`

业务键暂定为：

```text
timestamp + visitorid + event + itemid + transactionid
```

## 行为分布

| event | 行数 | 占比 |
|---|---:|---:|
| view | 2,664,312 | 96.67% |
| addtocart | 69,332 | 2.52% |
| transaction | 22,457 | 0.81% |

## transactionid 与行为类型

| event | 行数 | 有 transactionid | 无 transactionid |
|---|---:|---:|---:|
| view | 2,664,312 | 0 | 2,664,312 |
| addtocart | 69,332 | 0 | 69,332 |
| transaction | 22,457 | 22,457 | 0 |

## 缺失和格式问题

| 字段 | 空值行数 |
|---|---:|
| event | 0 |
| itemid | 0 |
| timestamp | 0 |
| transactionid | 2,733,644 |
| visitorid | 0 |

- CSV 字段数量异常：0
- 时间戳无法转换为整数：0
- 用户编号无法转换为整数：0
- 商品编号无法转换为整数：0
- 交易号无法转换为整数：0

`transactionid` 为空不代表数据缺失，普通浏览和加购行为通常没有交易号。需要在行为类型维度下解释该字段。

## 重复记录分布

| event | 重复行数 |
|---|---:|
| addtocart | 366 |
| view | 94 |

重复行按完整业务键判断：

```text
timestamp + visitorid + event + itemid + transactionid
```

## 商品类目

- 类目关系行数：1,669
- 不同类目数：1,669
- 不同父类目数：362
- 根类目行数：25
- 叶子类目数：1,307
- 格式异常行数：0

## 初步结论

1. `events.csv` 可以作为用户行为事实表的来源，但需要进一步确认重复业务键的业务含义。
2. `timestamp` 为毫秒时间戳，后续应转换为日期和小时，用于分区及趋势分析。
3. 用户、商品、行为和交易信息能够支撑 PV、UV、行为漏斗、用户活跃和商品热度分析。
4. `item_properties` 文件较大，本次仅记录文件规模、表头和物理行数，字段解析留到后续数据探查阶段。
5. 完整数据和运行产物保存在本地，不上传公开 GitHub 仓库。

## 复现方式

```text
python scripts/profile_events.py
```
