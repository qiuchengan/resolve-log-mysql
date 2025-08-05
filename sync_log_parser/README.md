# Sync日志解析系统

一个用于监控、解析和管理同步日志文件的Python系统。

## 功能特性

- **实时文件监控**: 自动监控指定目录中的新日志文件
- **智能日志解析**: 解析同步日志，统计成功/失败记录
- **文件自动备份**: 处理完成后自动将文件移动到备份目录
- **数据库存储**: 支持MySQL数据库存储解析结果（可选）
- **灵活配置**: 通过配置文件自定义各种参数
- **完整日志**: 详细的操作日志记录

## 系统要求

- Python 3.8+
- MySQL 5.7+ (可选，用于数据库存储)

## 安装和配置

### 1. 环境准备

```bash
# 克隆或下载项目
cd sync_log_parser

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置文件

复制并编辑配置文件：

```bash
cp config.ini.example config.ini
```

编辑 `config.ini` 文件，配置以下参数：

```ini
[database]
host = localhost
port = 3306
user = your_username
password = your_password
database = sync_logs

[directories]
watch_dir = /path/to/watch/directory
backup_dir = /path/to/backup/directory

[logging]
level = INFO
file = logs/sync_parser.log
max_size = 10
backup_count = 5
```

### 3. 数据库初始化（可选）

如果使用数据库存储功能：

```bash
# 测试数据库连接
python main.py --test-db

# 初始化数据库表
python scripts/init_database.py
```

## 使用方法

### 命令行参数

```bash
# 显示帮助信息
python main.py --help

# 使用默认配置启动
python main.py

# 使用指定配置文件
python main.py --config /path/to/config.ini

# 查看系统状态
python main.py --status

# 测试数据库连接
python main.py --test-db

# 显示版本信息
python main.py --version
```

### 基本使用流程

1. **启动监控**:
   ```bash
   python main.py
   ```

2. **将日志文件放入监控目录**: 系统会自动检测新文件并开始处理

3. **查看处理结果**: 检查备份目录和数据库（如果启用）中的处理结果

## 日志文件格式

系统支持以下格式的同步日志：

```
2024-01-15 10:30:15 [SUCCESS] 文件同步成功: file1.txt
2024-01-15 10:30:16 [ERROR] 文件同步失败: file2.txt - 网络连接超时
2024-01-15 10:30:17 [INFO] 开始同步任务
```

- `[SUCCESS]`: 成功记录
- `[ERROR]`: 失败记录
- 其他: 信息记录

## 测试

### 运行系统测试

```bash
# 运行完整系统测试
python test_system.py

# 测试日志解析功能
python test_parser.py

# 测试文件监控功能
python test_monitor.py
```

### 测试数据

项目包含测试数据文件 `test_data/sync_test.log`，可用于验证系统功能。

## 项目结构

```
sync_log_parser/
├── main.py                 # 主程序入口
├── config.ini.example      # 配置文件模板
├── requirements.txt        # Python依赖
├── README.md              # 项目说明
├── config/                # 配置模块
│   └── settings.py
├── core/                  # 核心功能模块
│   ├── database.py        # 数据库管理
│   ├── log_parser.py      # 日志解析
│   ├── file_monitor.py    # 文件监控
│   └── file_manager.py    # 文件管理
├── utils/                 # 工具模块
│   ├── logger.py          # 日志工具
│   └── console.py         # 控制台输出
├── scripts/               # 脚本文件
│   └── init_database.py   # 数据库初始化
├── test_data/             # 测试数据
│   ├── monitor/           # 监控目录
│   └── backup/            # 备份目录
└── logs/                  # 日志文件目录
```

## 配置说明

### 数据库配置

- `host`: MySQL服务器地址
- `port`: MySQL端口（默认3306）
- `user`: 数据库用户名
- `password`: 数据库密码
- `database`: 数据库名称

### 目录配置

- `watch_dir`: 监控目录，系统会监控此目录中的新文件
- `backup_dir`: 备份目录，处理完成的文件会移动到此目录

### 日志配置

- `level`: 日志级别（DEBUG, INFO, WARNING, ERROR）
- `file`: 日志文件路径
- `max_size`: 单个日志文件最大大小（MB）
- `backup_count`: 保留的日志文件数量

## 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查数据库服务是否运行
   - 验证用户名和密码
   - 确认数据库存在

2. **文件监控不工作**
   - 检查监控目录是否存在
   - 验证目录权限
   - 查看日志文件中的错误信息

3. **文件处理失败**
   - 检查备份目录权限
   - 确认文件格式正确
   - 查看详细错误日志

### 日志查看

系统日志保存在 `logs/sync_parser.log` 文件中，包含详细的操作记录和错误信息。

## 开发和扩展

### 添加新的日志格式支持

修改 `core/log_parser.py` 中的解析逻辑：

```python
def _parse_log_line(self, line: str) -> dict:
    # 添加新的解析规则
    pass
```

### 添加新的存储后端

实现新的数据库管理器，继承 `DatabaseManager` 基类。

## 许可证

本项目采用 MIT 许可证。

## 支持

如有问题或建议，请提交 Issue 或联系开发团队。