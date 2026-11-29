# Windows 本地 Spark 环境说明

本项目在 Windows 上使用以下环境：

- Python 3.11
- Java 17
- PySpark 3.5.3
- Spark 本地模式：`local[*]`

## 为什么需要 winutils.exe

Hadoop 的本地文件系统实现会在 Windows 上调用 `winutils.exe` 设置目录权限。
Spark 读取本地 CSV 通常不受影响，但写 Parquet 分区目录时需要该工具。

缺少它时会报错：

```text
HADOOP_HOME and hadoop.home.dir are unset
Unable to clear output directory
```

## 本地工具目录

本项目把 Windows Hadoop 工具放在：

```text
.tools/hadoop-3.3.6/bin/
├── winutils.exe
└── hadoop.dll
```

`.tools/` 已加入 `.gitignore`，不会提交到 GitHub。

## 文件来源

当前使用 `cdarlint/winutils` 中 Hadoop 3.3.6 的文件。该仓库不是 Apache 官方
Windows 二进制发布渠道，使用前应自行确认风险并进行安全扫描。

- 来源：https://github.com/cdarlint/winutils
- `winutils.exe` SHA-256：
  `496A591EB1E67DF2A620F710D529BA6DDFE1C19149E6647CC4E320BB0EFD8553`
- `hadoop.dll` SHA-256：
  `D7AB36A68518748CEF142BE2DA5069B4C763C2CD764C1D2E6AC48C7200405BE3`

本机文件未包含数字签名，已经使用 Windows Defender 进行本地扫描。

## 脚本中的环境变量

`scripts/load_ods_events.py` 在启动 SparkSession 前设置：

```text
HADOOP_HOME=.tools/hadoop-3.3.6
hadoop.home.dir=.tools/hadoop-3.3.6
PATH 包含 .tools/hadoop-3.3.6/bin
```

因此每次运行时不需要手动设置环境变量。

## 已知日志

- `NativeCodeLoader`：Windows 未加载本地 Hadoop 库，Spark 会使用 Java 实现。
- `MemoryManager`：并发写入器较多时自动缩小 Parquet 行组，不一定导致失败。
- `ERROR: Access denied`：部分 Windows Spark 进程退出时会出现，以程序最终退出码为准。

## 运行 ODS 导入

先确保完整原始数据位于 `data/raw`，然后执行：

```text
python scripts/load_ods_events.py
```

输出目录：

```text
data/processed/ods/events
```

运行期间不要同时启动第二个 Spark 脚本，避免 Windows 文件锁导致覆盖失败。

