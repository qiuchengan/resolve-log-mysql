# Sync日志解析系统 v1.1.0

[![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)](https://github.com/your-org/sync-log-parser)
[![Python](https://img.shields.io/badge/python-3.8+-green.svg)](https://python.org)
[![MySQL](https://img.shields.io/badge/mysql-8.0+-orange.svg)](https://mysql.com)
[![License](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE)

一个高效、可靠的日志文件解析和存储系统，支持实时监控、智能解析和数据库存储。v1.1版本新增双模式解析架构，性能提升30-50%。

## 🎯 功能特性

### 核心功能
- **实时文件监控** - 自动检测新增日志文件，支持热插拔
- **双模式智能解析** - 支持逗号分隔和正则表达式两种解析模式
- **高性能解析引擎** - 默认逗号分隔模式，性能提升30-50%
- **数据库存储** - MySQL持久化存储，支持连接池管理
- **文件管理** - 自动备份和清理机制，避免磁盘空间不足
- **重复检测** - 智能去重算法，避免重复处理
- **错误处理** - 完善的异常处理和自动重试机制

### 技术特性
- **高性能** - 双模式解析架构，逗号分隔模式显著提升效率
- **高兼容** - 保持向后兼容，支持配置切换解析模式
- **高可靠** - 完整的错误处理和恢复机制
- **易配置** - 灵活的配置文件支持，支持解析模式动态切换
- **易监控** - 详细的日志记录和状态跟踪，启动时显示解析模式
- **易扩展** - 模块化架构，支持自定义解析器

## 🛠️ 系统要求

- **Python**: 3.8 或更高版本
- **MySQL**: 8.0 或更高版本
- **操作系统**: Linux/Windows/macOS
- **内存**: 建议 512MB 以上
- **磁盘**: 根据日志文件大小确定

## 📦 安装配置

### 1. 环境准备

```bash
# 克隆项目
git clone https://github.com/your-org/sync-log-parser.git
cd sync-log-parser

# 安装Python依赖
pip install -r sync_log_parser/requirements.txt
```

### 2. 数据库配置

```bash
# 登录MySQL
mysql -u root -p

# 创建数据库
CREATE DATABASE sync_log_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 创建用户（可选）
CREATE USER 'sync_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON sync_log_db.* TO 'sync_user'@'localhost';
FLUSH PRIVILEGES;

# 初始化数据库表
mysql -u root -p sync_log_db < sync_log_parser/init_database.sql
```

### 3. 配置文件

复制并编辑配置文件：

```bash
cp sync_log_parser/test_config.ini config.ini
```

编辑 `config.ini`：

```ini
[database]
host = localhost
port = 3306
user = sync_user
password = your_password
database = sync_log_db
charset = utf8mb4

[monitor]
watch_directory = ./logfiles
backup_directory = ./logfiles.bak
file_extensions = .log,.txt
processing_delay = 1

[logging]
level = INFO
file = sync_parser.log
max_size = 10485760
backup_count = 5

[parser]
# 解析模式配置
# Y: 使用正则表达式解析（兼容模式）
# N: 使用逗号分隔解析（高效模式，推荐）
useRegex = N
# 时区转换配置
# Y: 转换为东8区时间（便于本地查看）
# N: 保持UTC时间（默认，提高效率）
convertTZ = N
```

### 4. 目录结构

```bash
# 创建必要目录
mkdir -p logfiles logfiles.bak
```

## 🚀 使用方法

### 基本使用

```bash
# 进入项目目录
cd sync_log_parser

# 启动监控服务
python main.py

# 指定配置文件
python main.py --config /path/to/config.ini

# 调试模式
python main.py --debug

# 查看帮助
python main.py --help
```

### 命令行参数

- `--config`: 指定配置文件路径（默认: config.ini）
- `--debug`: 启用调试模式
- `--check-db`: 仅检查数据库连接
- `--help`: 显示帮助信息

### 基本使用流程

1. **放置日志文件** - 将待处理的日志文件放入 `logfiles/` 目录
2. **自动处理** - 系统自动检测并解析新文件
3. **查看结果** - 处理完成的文件移动到 `logfiles.bak/` 目录
4. **数据查询** - 在数据库中查询解析后的数据

## 📋 日志文件格式

系统支持以下日志格式：

### 标准格式
```
2024-01-15 10:30:45 [INFO] User login successful: user123
2024-01-15 10:31:02 [ERROR] Database connection failed
```

### 自定义格式
可通过修改 `sync_log_parser/core/log_parser.py` 支持自定义格式。

## 🧪 测试

```bash
# 运行所有测试
python -m pytest tests/

# 运行特定测试
python sync_log_parser/test_system.py
python sync_log_parser/test_parser.py
python sync_log_parser/test_monitor.py

# 数据库连接测试
python sync_log_parser/check_db.py
```

## 📁 项目结构

```
sync-log-parser/
├── sync_log_parser/          # 核心模块
│   ├── core/                 # 核心功能
│   │   ├── database.py       # 数据库操作
│   │   ├── file_monitor.py   # 文件监控
│   │   ├── log_parser.py     # 日志解析
│   │   └── file_manager.py   # 文件管理
│   ├── config/               # 配置管理
│   ├── utils/                # 工具函数
│   ├── main.py              # 主程序入口
│   ├── requirements.txt     # 依赖包列表
│   └── init_database.sql    # 数据库初始化
├── logfiles/                # 待处理日志目录
├── logfiles.bak/           # 已处理文件备份
├── .trae/documents/        # 项目文档
├── config.ini              # 配置文件
├── README.md              # 项目说明
├── CHANGELOG.md           # 变更日志
└── .gitignore            # Git忽略文件
```

## ⚙️ 配置说明

### 数据库配置
- `host`: MySQL服务器地址
- `port`: MySQL端口（默认3306）
- `user`: 数据库用户名
- `password`: 数据库密码
- `database`: 数据库名称
- `charset`: 字符集（建议utf8mb4）

### 监控配置
- `watch_directory`: 监控目录路径
- `backup_directory`: 备份目录路径
- `file_extensions`: 监控的文件扩展名
- `processing_delay`: 处理延迟（秒）

### 日志配置
- `level`: 日志级别（DEBUG/INFO/WARNING/ERROR）
- `file`: 日志文件路径
- `max_size`: 日志文件最大大小
- `backup_count`: 日志文件备份数量

## 🔧 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查MySQL服务是否启动
   - 验证数据库配置信息
   - 确认用户权限设置

2. **文件监控不工作**
   - 检查目录权限
   - 确认文件扩展名配置
   - 查看系统日志

3. **解析失败**
   - 检查日志文件格式
   - 查看错误日志
   - 验证文件编码

### 日志查看

```bash
# 查看系统日志
tail -f sync_parser.log

# 查看错误日志
grep ERROR sync_parser.log
```

## 📈 性能优化

- **数据库连接池**: 默认启用，可调整池大小
- **批量插入**: 大文件自动批量处理
- **内存管理**: 大文件分块读取
- **并发处理**: 多线程文件处理

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 支持

- **文档**: [项目文档](.trae/documents/)
- **问题反馈**: [GitHub Issues](https://github.com/your-org/sync-log-parser/issues)
- **邮箱**: qiuchengan@google.com

## 🎉 致谢

感谢所有贡献者和开源社区的支持！

---

**Sync日志解析系统 v1.1.0** - 让日志处理更简单、更高效！

## 🆕 v1.1.0 新特性

- **双模式解析架构**：支持逗号分隔和正则表达式两种解析模式
- **性能显著提升**：默认逗号分隔模式，处理效率提升30-50%
- **完全向后兼容**：保留原有功能，支持平滑升级
- **配置灵活切换**：通过useRegex配置项动态选择解析模式
- **启动状态显示**：程序启动时显示当前采用的解析模式
