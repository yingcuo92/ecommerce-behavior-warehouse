# 电商用户行为离线数仓与经营分析平台

一个面向学习和求职展示的端到端数据工程项目：将公开电商用户行为数据按 ODS、DWD、DWS、ADS 四层建模，使用 Spark SQL 完成清洗与指标计算，并将结果写入 MySQL，最终通过简单看板展示经营指标。

> 当前状态：已完成数据画像和 ODS 按日期分区导入；DWD、DWS、ADS 尚在开发。

## 当前进度

- [x] 获取 RetailRocket 电商行为数据
- [x] 完成 `events.csv`、类目表和商品属性文件的规模检查
- [x] 完成数据字典和可重复运行的数据画像脚本
- [x] 生成包含浏览、加购和交易的 14 天开发样本
- [x] 搭建 Python 3.11、Java 17 和 PySpark 3.5.3 环境
- [x] 将 2,756,101 条原始事件按 `dt` 写入 139 个 ODS 日期分区
- [ ] 完成 DWD、DWS、ADS 模型和指标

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
- Python 3.11
- Java 17
- PySpark 3.5.3 / Spark SQL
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
│   └── sample/          # 本地开发样本，许可证确认前不提交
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
- [x] 原始数据按日期写入 ODS
- [ ] 完成 DWD、DWS、ADS 核心表
- [ ] 至少输出 5 个业务指标
- [ ] 同一天的数据重复运行不会产生重复结果
- [ ] 有基础数据质量检查和异常数据输出
- [ ] ADS 数据写入 MySQL
- [ ] 提供至少一个可视化页面
- [ ] README、数据字典和运行说明完整

## 数据说明

数据集为 [RetailRocket E-commerce Dataset](https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset)。

- 字段和业务键说明：[`docs/data-dictionary.md`](docs/data-dictionary.md)
- 数据画像报告：[`docs/data-profile.md`](docs/data-profile.md)
- ODS 设计说明：[`docs/ods-design.md`](docs/ods-design.md)
- Windows Spark 环境说明：[`docs/windows-spark-setup.md`](docs/windows-spark-setup.md)

原始数据共有 2,756,101 条用户行为记录，包含 1,407,580 个用户和 235,061 个商品。公开数据集不会直接提交到本仓库。

## 快速开始

建议使用 Python 3.11、Java 17 和 PySpark 3.5.3。Windows 本地写入 ODS 还需要配置
`winutils.exe`，详细步骤见 [`docs/windows-spark-setup.md`](docs/windows-spark-setup.md)。

安装 Python 依赖：

```text
python -m pip install -r requirements.txt
```

将原始数据放入 `data/raw` 后，依次执行：

```text
python scripts/profile_events.py
python scripts/create_sample.py
python scripts/load_ods_events.py
```

ODS 输出位置：

```text
data/processed/ods/events
```

## 开发计划

- [x] 完成数据探查和数据字典
- [x] 完成 PySpark 环境与 ODS 导入
- [ ] 完成 DWD 清洗与维表
- [ ] 完成 DWS / ADS 指标
- [ ] 完成 MySQL 结果写入
- [ ] 完成可视化看板
- [ ] 完成数据质量检查和幂等重跑
- [ ] 完成测试、文档和演示材料

