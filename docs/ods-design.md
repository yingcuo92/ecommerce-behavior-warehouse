# ODS 设计说明

## 1. 目标

ODS 层保存从原始 CSV 读取的事件数据，并增加日期分区字段 `dt`。本层不做业务去重、
指标计算或维表关联，保留后续 DWD 清洗所需的原始信息。

## 2. 输入

- 文件：`data/raw/events.csv`
- 数据行数：2,756,101
- 时间范围：2015-05-03 至 2015-09-18（UTC+8）
- 字段：
  - `timestamp`
  - `visitorid`
  - `event`
  - `itemid`
  - `transactionid`

## 3. 输出

输出目录：

```text
data/processed/ods/events
```

输出格式和字段：

- 文件格式：Parquet
- 日期分区：139 个 `dt=yyyy-MM-dd` 目录
- `timestamp`：BIGINT，Unix 毫秒时间戳
- `visitorid`：STRING
- `event`：STRING
- `itemid`：STRING
- `transactionid`：STRING，浏览和加购行为为空
- `dt`：DATE，根据 UTC+8 转换得到

## 4. 写入规则

- 按照 `dt` 使用 `partitionBy` 分区
- 写入前使用 `repartition(4, "dt")` 控制本地写入任务数量
- 使用 `mode("overwrite")` 支持首次阶段的数据重建
- 写入后重新读取 ODS，并校验行数仍为 2,756,101

## 5. 保留的数据问题

ODS 层暂不处理以下问题：

- 460 条完整业务键重复记录
- `transactionid` 在非交易行为中的业务性空值
- 商品和用户编号仍为字符串
- 商品属性表尚未解析和关联

这些问题将在 DWD 层根据数据字典中的规则处理。

## 6. 验收结果

- ODS 行数与原始 CSV 一致
- 日期分区数量为 139
- 最小日期：2015-05-03
- 最大日期：2015-09-18
- ODS 可以从 Spark 重新读取

