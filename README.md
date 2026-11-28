# 电商用户行为离线数仓与经营分析平台

一个面向学习和求职展示的端到端数据工程项目：将公开电商用户行为数据按 ODS、DWD、DWS、ADS 四层建模，使用 Spark SQL 完成清洗与指标计算，并将结果写入 MySQL，最终通过简单看板展示经营指标。

> 当前状态：项目初始化，MVP 开发中。后续成果和性能数据以实际运行结果为准。

## 项目目标

- 使用 Python 完成原始数据下载、检查和按日期分区
- 使用 PySpark / Spark SQL 完成数据清洗、去重、维表关联和聚合
- 建立 ODS、DWD、DWS、ADS 分层数据模型
- 输出 PV/UV、转化漏斗、留存、商品排行等核心指标
- 支持按日期重跑，并保证重复运行不会重复出数
- 将 ADS 指标写入 MySQL，并提供简单可视化页面

## 计划架构

```text
公开电商行为数据
        |
        v
Python 采集与校验
        |
        v
ODS 原始 Parquet 数据
        |
        v
PySpark / Spark SQL 清洗与建模
        |
        +--> DWD 明细数据
        |
        +--> DWS 汇总数据
        |
        +--> ADS 指标数据
                  |
                  v
                MySQL
                  |
                  v
             可视化看板
```

## 技术栈

- Python
- PySpark / Spark SQL
- Parquet
- MySQL
- Git
- FastAPI + ECharts（待实现）
- Airflow（可选，核心链路完成后再接入）

## 项目结构

```text
.
├── config/              # 本地配置示例
├── dashboard/           # 看板代码
├── data/
│   ├── raw/             # 原始数据，不提交大文件
│   └── sample/          # 可提交的小样本
├── docs/                # 项目范围、数据字典和设计说明
├── scripts/             # 环境检查和任务运行脚本
├── sql/                 # 分层建表与指标 SQL
├── src/
│   ├── ingestion/       # 数据采集与 ODS 写入
│   ├── serving/         # MySQL 写入和查询服务
│   └── transform/       # Spark 清洗与分层建模
└── tests/               # 测试
```

## MVP 验收标准

- [ ] 能启动一次完整的端到端任务
- [ ] 原始数据按日期写入 ODS
- [ ] 完成 DWD、DWS、ADS 核心表
- [ ] 至少输出 5 个业务指标
- [ ] 同一天的数据重复运行不会产生重复结果
- [ ] 有基础数据质量检查和异常数据输出
- [ ] ADS 数据写入 MySQL
- [ ] 提供至少一个可视化页面
- [ ] README、数据字典和运行说明完整

## 数据说明

数据源和字段说明将在完成数据探查后补充到 [`docs/data-dictionary.md`](docs/data-dictionary.md)。

公开数据集不会直接提交到本仓库。原始数据和运行产物请放在 `data/raw/`，并通过下载脚本或说明复现。

## 快速开始

开发环境尚在搭建，运行命令会在 MVP 完成后补充。

## 开发计划

- [ ] 完成数据探查与 ODS 导入
- [ ] 完成 DWD 清洗与维表
- [ ] 完成 DWS / ADS 指标
- [ ] 完成 MySQL 结果写入
- [ ] 完成可视化看板
- [ ] 完成数据质量检查和幂等重跑
- [ ] 完成测试、文档和演示材料

