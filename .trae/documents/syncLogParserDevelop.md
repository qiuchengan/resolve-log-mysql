# Sync日志解析系统开发指南 v1.0

## 1. 环境搭建

### 1.1 系统要求

**基础环境：**
- Python 3.8+ （推荐Python 3.9+）
- MySQL 5.7+ 或 MariaDB 10.3+
- Linux/Windows/macOS 操作系统
- 至少 512MB 可用内存
- 至少 1GB 可用磁盘空间

**权限要求：**
- 监控目录的读取权限
- 备份目录的写入权限
- MySQL数据库的读写权限

### 1.2 环境安装

**1. Python环境准备**
```bash
# 检查Python版本
python3 --version

# 创建虚拟环境（推荐）
python3 -m venv sync_parser_env
source sync_parser_env/bin/activate  # Linux/macOS
# 或
sync_parser_env\Scripts\activate     # Windows
```

**2. 依赖包安装**
```bash
# 安装项目依赖
pip install -r requirements.txt

# 或手动安装
pip install watchdog>=2.1.0
pip install pymysql>=1.0.0
pip install colorama>=0.4.4
```

**3. MySQL数据库准备**
```sql
-- 创建数据库用户
CREATE USER 'import_log'@'localhost' IDENTIFIED BY '123456';
GRANT ALL PRIVILEGES ON obs_logs.* TO 'import_log'@'localhost';
FLUSH PRIVILEGES;

-- 执行数据库初始化脚本
source init_database.sql;
```

### 1.3 目录结构

```
sync_log_parser/
├── main.py                 # 主程序入口
├── config.ini             # 配置文件
├── requirements.txt       # 依赖包列表
├── init_database.sql      # 数据库初始化脚本
├── check_db.py           # 数据库检查工具
├── test_system.py        # 系统测试脚本
├── README.md             # 项目说明文档
├── core/                 # 核心模块目录
│   ├── __init__.py
│   ├── database.py       # 数据库操作模块
│   ├── log_parser.py     # 日志解析模块
│   └── file_monitor.py   # 文件监控模块
├── logfiles/             # 监控目录（需要创建）
└── logfiles.bak/         # 备份目录（自动创建）
```

## 2. 配置说明

### 2.1 配置文件详解

**config.ini配置项说明：**

```ini
[database]
host = localhost          # MySQL服务器地址
port = 3306              # MySQL端口号
user = import_log        # 数据库用户名
password = 123456        # 数据库密码
database = obs_logs      # 数据库名称
charset = utf8mb4        # 字符集

[directories]
watch_dir = /path/to/logfiles      # 监控目录路径
backup_dir = /path/to/logfiles.bak # 备份目录路径

[logging]
level = INFO             # 日志级别：DEBUG/INFO/WARNING/ERROR
file = sync_parser.log   # 日志文件名
max_size = 10485760     # 日志文件最大大小（字节）
backup_count = 5        # 日志文件备份数量
```

### 2.2 环境变量配置（可选）

```bash
# 设置环境变量覆盖配置文件
export SYNC_DB_HOST=localhost
export SYNC_DB_PORT=3306
export SYNC_DB_USER=import_log
export SYNC_DB_PASSWORD=123456
export SYNC_DB_NAME=obs_logs
export SYNC_WATCH_DIR=/path/to/logfiles
export SYNC_BACKUP_DIR=/path/to/logfiles.bak
```

## 3. 架构设计

```mermaid
graph TD
    A[文件监控服务] --> B[日志解析引擎]
    B --> C[数据库操作层]
    C --> D[MySQL数据库]
    A --> E[文件管理模块]
    E --> F[备份目录]
    B --> G[控制台输出]
    
    subgraph "核心组件"
        A
        B
        C
        E
    end
    
    subgraph "存储层"
        D
        F
    end
    
    subgraph "用户界面"
        G
    end
```

## 4. 技术描述

- **核心语言**: Python 3.8+
- **文件监控**: watchdog 2.1+
- **数据库驱动**: pymysql 1.0+
- **配置管理**: configparser (内置)
- **日志处理**: logging (内置)
- **正则表达式**: re (内置)
- **文件操作**: os, shutil (内置)

## 3. 路由定义

作为后台服务程序，主要包含以下处理流程：

| 处理流程 | 触发条件 | 处理逻辑 |
|----------|----------|----------|
| 文件监控启动 | 系统启动 | 初始化watchdog监控器，监听logfiles目录 |
| 新文件检测 | 文件创建/移动事件 | 检查文件名是否包含"sync"关键字 |
| 重复文件检查 | 检测到sync文件 | 查询数据库files表，检查文件是否已存在 |
| 日志解析处理 | 新sync文件 | 根据文件内容格式进行解析和数据提取 |
| 数据库写入 | 解析完成 | 将文件信息和内容分别写入files和contents表 |
| 文件归档 | 写入成功 | 移动文件到logfiles.bak目录 |

## 4. 数据模型

### 4.1 数据模型定义

```mermaid
erDiagram
    FILES ||--o{ CONTENTS : contains
    
    FILES {
        int id PK
        string filename
        bigint file_size
        int line_count
        string file_type
        datetime import_time
        datetime created_at
    }
    
    CONTENTS {
        int id PK
        int file_id FK
        string source_filename
        datetime log_timestamp
        string file_size_str
        string md5_value
        string source_path
        string destination_path
        int cost_ms
        int status_code
        string message_type
        text message_content
        string request_id
        datetime created_at
    }
```

### 4.2 数据定义语言

#### Files表 (文件记录表)
```sql
-- 创建数据库
CREATE DATABASE IF NOT EXISTS obs_logs CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE obs_logs;

-- 创建files表
CREATE TABLE files (
    id INT AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL UNIQUE COMMENT '文件名',
    file_size BIGINT DEFAULT 0 COMMENT '文件大小(字节)',
    line_count INT DEFAULT 0 COMMENT '文件行数',
    file_type ENUM('success', 'failed', 'unknown') DEFAULT 'unknown' COMMENT '文件类型',
    import_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '导入时间',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_filename (filename),
    INDEX idx_import_time (import_time),
    INDEX idx_file_type (file_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='日志文件记录表';

-- 创建contents表
CREATE TABLE contents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    file_id INT NOT NULL COMMENT '关联的文件ID',
    source_filename VARCHAR(255) NOT NULL COMMENT '源日志文件名',
    log_timestamp DATETIME COMMENT '日志时间戳',
    file_size_str VARCHAR(50) COMMENT '文件大小字符串',
    md5_value VARCHAR(32) COMMENT 'MD5值',
    source_path TEXT COMMENT '源路径',
    destination_path TEXT COMMENT '目标路径',
    cost_ms INT COMMENT '耗时(毫秒)',
    status_code INT COMMENT '状态码',
    message_type ENUM('success', 'error', 'info') COMMENT '消息类型',
    message_content TEXT COMMENT '消息内容',
    request_id VARCHAR(100) COMMENT '请求ID',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (file_id) REFERENCES files(id) ON DELETE CASCADE,
    INDEX idx_file_id (file_id),
    INDEX idx_log_timestamp (log_timestamp),
    INDEX idx_status_code (status_code),
    INDEX idx_message_type (message_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='日志内容记录表';
```

## 5. 开发流程

### 5.1 开发环境搭建

**1. 克隆项目（如果使用Git）**
```bash
git clone <repository_url>
cd sync_log_parser
```

**2. 创建开发环境**
```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 创建必要目录
mkdir -p logfiles logfiles.bak
```

**3. 配置开发数据库**
```bash
# 复制配置文件模板
cp config.ini.example config.ini

# 编辑配置文件
vim config.ini

# 初始化数据库
mysql -u root -p < init_database.sql
```

### 5.2 开发规范

**代码风格：**
- 遵循PEP 8 Python代码规范
- 使用4个空格缩进，不使用Tab
- 行长度不超过88字符
- 函数和类使用docstring文档
- 变量和函数使用snake_case命名
- 类使用PascalCase命名
- 常量使用UPPER_CASE命名

**注释规范：**
```python
# 单行注释使用#，注释前有一个空格

def function_name(param1, param2):
    """
    函数说明文档
    
    Args:
        param1 (str): 参数1说明
        param2 (int): 参数2说明
    
    Returns:
        bool: 返回值说明
    
    Raises:
        ValueError: 异常说明
    """
    pass
```

**错误处理：**
- 使用具体的异常类型，避免使用裸露的except
- 记录详细的错误日志
- 对外部依赖（数据库、文件系统）进行异常处理
- 实现重试机制处理临时性错误

### 5.3 测试指南

**单元测试：**
```bash
# 运行系统测试
python test_system.py

# 检查数据库连接
python check_db.py
```

**集成测试：**
```bash
# 创建测试日志文件
echo "test log content" > logfiles/test_sync_success.log

# 启动系统
python main.py

# 验证数据库中的数据
mysql -u import_log -p obs_logs -e "SELECT * FROM files;"
```

**性能测试：**
- 测试大文件处理能力（>100MB）
- 测试并发文件处理
- 测试长时间运行稳定性
- 监控内存使用情况

### 5.4 调试技巧

**日志调试：**
```python
# 设置调试级别
[logging]
level = DEBUG

# 查看详细日志
tail -f sync_parser.log
```

**数据库调试：**
```sql
-- 查看处理状态
SELECT filename, file_type, import_time FROM files ORDER BY import_time DESC LIMIT 10;

-- 查看错误记录
SELECT * FROM contents WHERE message_type = 'error';

-- 统计处理情况
SELECT file_type, COUNT(*) as count FROM files GROUP BY file_type;
```

## 6. 核心代码实现

### 6.1 项目结构
```
sync_log_parser/
├── main.py                 # 主程序入口
├── config.ini             # 配置文件
├── requirements.txt       # 依赖包列表
├── init_database.sql      # 数据库初始化脚本
├── check_db.py           # 数据库检查工具
├── test_system.py        # 系统测试脚本
├── README.md             # 项目说明文档
├── core/                 # 核心模块目录
│   ├── __init__.py
│   ├── database.py       # 数据库操作模块
│   ├── log_parser.py     # 日志解析模块
│   └── file_monitor.py   # 文件监控模块
├── logfiles/             # 监控目录（需要创建）
└── logfiles.bak/         # 备份目录（自动创建）
```

### 6.2 main.py 主程序入口

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sync日志解析系统主程序
实时监控日志文件变化，解析并存储到数据库
"""

import sys
import signal
import configparser
from pathlib import Path
from core.file_monitor import SyncFileMonitor
from core.database import DatabaseManager

def load_config():
    """加载配置文件"""
    config = configparser.ConfigParser()
    config_file = Path(__file__).parent / 'config.ini'
    
    if not config_file.exists():
        print(f"配置文件不存在: {config_file}")
        sys.exit(1)
    
    config.read(config_file, encoding='utf-8')
    return config

def signal_handler(signum, frame):
    """信号处理器，优雅退出"""
    print("\n收到退出信号，正在停止监控...")
    sys.exit(0)

def main():
    """主函数"""
    # 注册信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 加载配置
    config = load_config()
    
    # 初始化数据库管理器
    db_manager = DatabaseManager(config)
    
    # 测试数据库连接
    if not db_manager.test_connection():
        print("数据库连接失败，程序退出")
        sys.exit(1)
    
    # 初始化文件监控器
    monitor = SyncFileMonitor(config, db_manager)
    
    # 启动监控
    print("Sync日志解析系统启动成功")
    print(f"监控目录: {config.get('directories', 'watch_dir')}")
    print("按 Ctrl+C 停止监控")
    
    try:
        monitor.start()
    except KeyboardInterrupt:
        print("\n监控已停止")
    finally:
        monitor.stop()

if __name__ == '__main__':
    main()
```

### 6.3 文件监控模块 (core/file_monitor.py)
```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import signal
import time
from pathlib import Path

from core.file_monitor import FileMonitor
from core.database import DatabaseManager
from utils.logger import setup_logger
from utils.console import ConsoleOutput
from config.settings import Settings

def signal_handler(signum, frame):
    """信号处理器"""
    console.info("接收到停止信号，正在关闭系统...")
    sys.exit(0)

def main():
    """主函数"""
    # 设置信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 初始化组件
    global console
    console = ConsoleOutput()
    logger = setup_logger()
    settings = Settings()
    
    console.info("Sync日志解析系统启动中...")
    
    try:
        # 初始化数据库
        db_manager = DatabaseManager(settings.database_config)
        db_manager.init_database()
        console.success("数据库连接成功")
        
        # 初始化文件监控
        monitor = FileMonitor(
            watch_dir=settings.watch_directory,
            backup_dir=settings.backup_directory,
            db_manager=db_manager,
            console=console
        )
        
        console.success("Sync日志解析系统启动成功")
        console.info(f"监控目录: {settings.watch_directory}")
        console.info(f"备份目录: {settings.backup_directory}")
        
        # 启动监控
        monitor.start()
        
        # 保持程序运行
        while True:
            time.sleep(1)
            
    except Exception as e:
        console.error(f"系统启动失败: {str(e)}")
        logger.error(f"System startup failed: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
```

### 6.4 日志解析模块 (core/log_parser.py)
```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from .log_parser import LogParser
from .file_manager import FileManager

class SyncFileHandler(FileSystemEventHandler):
    """Sync文件事件处理器"""
    
    def __init__(self, backup_dir, db_manager, console):
        self.backup_dir = backup_dir
        self.db_manager = db_manager
        self.console = console
        self.log_parser = LogParser()
        self.file_manager = FileManager(backup_dir)
        
    def on_created(self, event):
        """文件创建事件"""
        if not event.is_directory:
            self._process_file(event.src_path)
    
    def on_moved(self, event):
        """文件移动事件"""
        if not event.is_directory:
            self._process_file(event.dest_path)
    
    def _process_file(self, file_path):
        """处理文件"""
        file_path = Path(file_path)
        filename = file_path.name
        
        # 检查是否为sync文件
        if 'sync' not in filename.lower():
            return
        
        # 检查文件是否已处理
        if self.db_manager.is_file_processed(filename):
            self.console.warning(f"{filename} 已导入过")
            return
        
        self.console.info(f"正在导入 {filename}")
        
        try:
            # 解析文件
            file_info, log_entries = self.log_parser.parse_file(file_path)
            
            # 写入数据库
            file_id = self.db_manager.insert_file_record(filename, file_info)
            self.db_manager.insert_log_contents(file_id, filename, log_entries)
            
            # 移动文件到备份目录
            self.file_manager.move_to_backup(file_path)
            
            self.console.success(f"{filename} 导入完成")
            
        except Exception as e:
            self.console.error(f"处理文件 {filename} 失败: {str(e)}")

class FileMonitor:
    """文件监控器"""
    
    def __init__(self, watch_dir, backup_dir, db_manager, console):
        self.watch_dir = Path(watch_dir)
        self.backup_dir = Path(backup_dir)
        self.db_manager = db_manager
        self.console = console
        self.observer = Observer()
        
        # 确保目录存在
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
    def start(self):
        """启动监控"""
        event_handler = SyncFileHandler(
            self.backup_dir, 
            self.db_manager, 
            self.console
        )
        
        self.observer.schedule(
            event_handler, 
            str(self.watch_dir), 
            recursive=False
        )
        
        self.observer.start()
        self.console.info("文件监控服务已启动")
        
        # 处理已存在的文件
        self._process_existing_files(event_handler)
    
    def _process_existing_files(self, handler):
        """处理已存在的文件"""
        for file_path in self.watch_dir.glob('*sync*'):
            if file_path.is_file():
                handler._process_file(str(file_path))
    
    def stop(self):
        """停止监控"""
        self.observer.stop()
        self.observer.join()
        self.console.info("文件监控服务已停止")
```

### 6.5 配置文件 (config.ini)
```ini
[database]
host = localhost
port = 3306
user = root
password = your_password
database = obs_logs
charset = utf8mb4

[directories]
watch_dir = ./logfiles
backup_dir = ./logfiles.bak

[logging]
level = INFO
file = sync_parser.log
max_size = 10485760
backup_count = 5
```

### 6.6 依赖包列表 (requirements.txt)
```
watchdog>=2.1.0
pymysql>=1.0.0
colorama>=0.4.4
```

## 7. 部署说明

### 7.1 环境要求
- Python 3.8+
- MySQL 5.7+ 或 MariaDB 10.3+
- 操作系统：Windows 10+, Linux, macOS

### 7.2 安装步骤
```bash
# 1. 克隆或下载项目代码
# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置数据库
# 编辑 config.ini 文件，设置数据库连接信息

# 4. 初始化数据库
# 执行SQL脚本创建数据库和表

# 5. 启动程序
python main.py
```

### 7.3 运行模式
- **前台运行**：`python main.py`
- **后台运行**：`nohup python main.py > sync_parser.log 2>&1 &`
- **系统服务**：可配置为systemd服务或Windows服务
