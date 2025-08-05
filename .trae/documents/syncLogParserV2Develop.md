# Sync日志解析系统 v2.0 开发指南

## 1. 开发环境搭建

### 1.1 系统要求

- **操作系统**: Ubuntu 18.04+ / Debian 10+ / CentOS 8+
- **Python版本**: Python 3.8+
- **数据库**: MySQL 8.0+ / MariaDB 10.3+
- **系统服务**: systemd
- **开发工具**: Git, Docker (可选)

### 1.2 环境准备

#### 安装系统依赖
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3 python3-pip python3-venv python3-dev
sudo apt install -y mysql-server mysql-client libmysqlclient-dev
sudo apt install -y build-essential git curl wget
sudo apt install -y systemd-dev pkg-config

# CentOS/RHEL
sudo yum update
sudo yum install -y python3 python3-pip python3-devel
sudo yum install -y mysql-server mysql-devel
sudo yum install -y gcc gcc-c++ make git curl wget
sudo yum install -y systemd-devel pkgconfig
```

#### 创建开发环境
```bash
# 克隆项目
git clone https://github.com/qiuchengan/resolve-log-mysql.git
cd resolve-log-mysql

# 切换到v2.0开发分支
git checkout -b v2.0-dev

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 升级pip
pip install --upgrade pip setuptools wheel

# 安装开发依赖
pip install -r requirements-dev.txt
```

### 1.3 依赖包管理

#### requirements.txt (生产环境)
```txt
# 数据库连接
PyMySQL>=1.0.2
sqlalchemy>=1.4.0

# 文件监控
watchdog>=2.1.0

# 配置管理
configparser>=5.0.0

# 日志处理
colorama>=0.4.4

# 系统集成
psutil>=5.8.0
python-daemon>=2.3.0

# 信号处理
signal>=0.1.0

# JSON处理
orjson>=3.6.0

# 时间处理
python-dateutil>=2.8.0

# 加密和哈希
cryptography>=3.4.0
hashlib>=1.0.0
```

#### requirements-dev.txt (开发环境)
```txt
# 包含生产依赖
-r requirements.txt

# 测试框架
pytest>=6.2.0
pytest-cov>=2.12.0
pytest-mock>=3.6.0
pytest-asyncio>=0.15.0

# 代码质量
flake8>=3.9.0
black>=21.5.0
isort>=5.9.0
mypy>=0.910
pylint>=2.8.0

# 文档生成
sphinx>=4.0.0
sphinx-rtd-theme>=0.5.0

# 开发工具
ipython>=7.24.0
ipdb>=0.13.0

# 性能分析
memory-profiler>=0.58.0
line-profiler>=3.3.0

# 安全检查
bandit>=1.7.0
safety>=1.10.0

# 构建工具
setuptools>=57.0.0
wheel>=0.36.0
twine>=3.4.0

# 包管理
pip-tools>=6.1.0
```

### 1.4 数据库配置

#### 开发数据库设置
```bash
# 启动MySQL服务
sudo systemctl start mysql
sudo systemctl enable mysql

# 创建开发数据库和用户
sudo mysql -u root -p << EOF
CREATE DATABASE obs_logs_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'sync_parser_dev'@'localhost' IDENTIFIED BY 'dev_password_123';
GRANT ALL PRIVILEGES ON obs_logs_dev.* TO 'sync_parser_dev'@'localhost';
FLUSH PRIVILEGES;
EOF
```

#### 测试数据库设置
```bash
# 创建测试数据库
sudo mysql -u root -p << EOF
CREATE DATABASE obs_logs_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'sync_parser_test'@'localhost' IDENTIFIED BY 'test_password_123';
GRANT ALL PRIVILEGES ON obs_logs_test.* TO 'sync_parser_test'@'localhost';
FLUSH PRIVILEGES;
EOF
```

## 2. 项目结构

### 2.1 目录结构

```
resolve-log-mysql/
├── sync_log_parser/                 # 主程序包
│   ├── __init__.py                 # 包初始化
│   ├── main.py                     # 主程序入口
│   ├── config/                     # 配置管理模块
│   │   ├── __init__.py
│   │   ├── manager.py              # 配置管理器
│   │   ├── validator.py            # 配置验证器
│   │   └── loader.py               # 配置加载器
│   ├── logging/                    # 日志管理模块
│   │   ├── __init__.py
│   │   ├── manager.py              # 日志管理器
│   │   ├── formatters.py           # 日志格式化器
│   │   └── handlers.py             # 日志处理器
│   ├── monitoring/                 # 文件监控模块
│   │   ├── __init__.py
│   │   ├── watcher.py              # 文件监控器
│   │   ├── processor.py            # 文件处理器
│   │   └── backup.py               # 备份管理器
│   ├── database/                   # 数据库模块
│   │   ├── __init__.py
│   │   ├── manager.py              # 数据库管理器
│   │   ├── models.py               # 数据模型
│   │   ├── connection.py           # 连接管理
│   │   └── migrations.py           # 数据库迁移
│   ├── service/                    # 服务控制模块
│   │   ├── __init__.py
│   │   ├── controller.py           # 服务控制器
│   │   ├── daemon.py               # 守护进程
│   │   └── signals.py              # 信号处理
│   ├── health/                     # 健康检查模块
│   │   ├── __init__.py
│   │   ├── checker.py              # 健康检查器
│   │   └── metrics.py              # 指标收集器
│   └── utils/                      # 工具模块
│       ├── __init__.py
│       ├── file_utils.py           # 文件工具
│       ├── time_utils.py           # 时间工具
│       └── crypto_utils.py         # 加密工具
├── tests/                          # 测试目录
│   ├── __init__.py
│   ├── unit/                       # 单元测试
│   │   ├── test_config.py
│   │   ├── test_logging.py
│   │   ├── test_monitoring.py
│   │   ├── test_database.py
│   │   └── test_service.py
│   ├── integration/                # 集成测试
│   │   ├── test_end_to_end.py
│   │   ├── test_database_integration.py
│   │   └── test_service_integration.py
│   ├── fixtures/                   # 测试数据
│   │   ├── config/
│   │   ├── logs/
│   │   └── database/
│   └── conftest.py                 # pytest配置
├── scripts/                        # 构建和部署脚本
│   ├── build-deb.sh               # deb包构建脚本
│   ├── install.sh                  # 安装脚本
│   ├── migrate-v1-to-v2.py         # 迁移脚本
│   └── health-check.sh             # 健康检查脚本
├── packaging/                      # 打包相关文件
│   ├── debian/                     # deb包配置
│   │   ├── control
│   │   ├── preinst
│   │   ├── postinst
│   │   ├── prerm
│   │   ├── postrm
│   │   └── conffiles
│   ├── systemd/                    # systemd配置
│   │   └── sync-log-parser.service
│   └── config/                     # 默认配置文件
│       ├── config.conf
│       ├── database.conf
│       ├── logging.conf
│       └── directories.conf
├── docs/                           # 文档目录
│   ├── api/                        # API文档
│   ├── deployment/                 # 部署文档
│   └── development/                # 开发文档
├── .trae/                          # Trae AI文档
│   └── documents/
│       ├── syncLogParserV2Design.md
│       ├── syncLogParserV2Architecture.md
│       └── syncLogParserV2Develop.md
├── requirements.txt                # 生产依赖
├── requirements-dev.txt            # 开发依赖
├── setup.py                        # 包安装配置
├── pyproject.toml                  # 项目配置
├── .gitignore                      # Git忽略文件
├── .flake8                         # flake8配置
├── .pylintrc                       # pylint配置
├── pytest.ini                     # pytest配置
├── Dockerfile                      # Docker配置
├── docker-compose.yml              # Docker Compose配置
├── Makefile                        # 构建配置
├── CHANGELOG.md                    # 变更日志
├── README.md                       # 项目说明
└── LICENSE                         # 许可证
```

### 2.2 核心模块说明

#### 配置管理模块 (config/)
- **manager.py**: 统一配置管理，支持多文件配置
- **validator.py**: 配置文件验证和类型检查
- **loader.py**: 配置文件加载和热重载

#### 日志管理模块 (logging/)
- **manager.py**: 双重日志系统管理
- **formatters.py**: 服务日志和应用日志格式化
- **handlers.py**: 日志轮转和输出处理

#### 文件监控模块 (monitoring/)
- **watcher.py**: 基于watchdog的文件监控
- **processor.py**: 日志文件解析和处理
- **backup.py**: 文件备份和恢复管理

#### 数据库模块 (database/)
- **manager.py**: 数据库连接池和事务管理
- **models.py**: SQLAlchemy数据模型定义
- **connection.py**: 数据库连接和重连机制
- **migrations.py**: 数据库版本迁移

#### 服务控制模块 (service/)
- **controller.py**: systemd服务集成
- **daemon.py**: 守护进程实现
- **signals.py**: 信号处理和优雅停止

## 3. 开发流程

### 3.1 代码规范

#### Python代码风格
```python
# 使用Black格式化
black --line-length 88 sync_log_parser/

# 使用isort排序导入
isort sync_log_parser/

# 使用flake8检查代码质量
flake8 sync_log_parser/

# 使用mypy进行类型检查
mypy sync_log_parser/

# 使用pylint进行代码分析
pylint sync_log_parser/
```

#### 代码风格配置

**.flake8**
```ini
[flake8]
max-line-length = 88
select = E,W,F
ignore = E203,E501,W503
exclude = 
    .git,
    __pycache__,
    venv,
    .venv,
    build,
    dist
```

**pyproject.toml**
```toml
[tool.black]
line-length = 88
target-version = ['py38']
include = '\.pyi?$'
exclude = '''
(
  /(
      \.eggs
    | \.git
    | \.hg
    | \.mypy_cache
    | \.tox
    | \.venv
    | _build
    | buck-out
    | build
    | dist
  )/
)
'''

[tool.isort]
profile = "black"
line_length = 88
multi_line_output = 3
include_trailing_comma = true
force_grid_wrap = 0
use_parentheses = true
ensure_newline_before_comments = true

[tool.mypy]
python_version = "3.8"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
```

### 3.2 Git工作流

#### 分支策略
```bash
# 主分支
main                    # 稳定版本
v2.0-dev               # v2.0开发主分支

# 功能分支
feature/service-daemon  # 服务化功能
feature/deb-packaging   # deb打包功能
feature/dual-logging    # 双重日志系统
feature/config-mgmt     # 配置管理

# 修复分支
hotfix/v2.0.1          # 紧急修复
bugfix/database-conn   # bug修复
```

#### 提交规范
```bash
# 提交消息格式
<type>(<scope>): <subject>

<body>

<footer>

# 类型说明
feat:     新功能
fix:      bug修复
docs:     文档更新
style:    代码格式化
refactor: 代码重构
test:     测试相关
chore:    构建过程或辅助工具的变动

# 示例
feat(service): add systemd service integration

- Implement ServiceController class
- Add signal handlers for graceful shutdown
- Create systemd service file template
- Add daemon mode support

Closes #123
```

### 3.3 开发工作流

```bash
# 1. 创建功能分支
git checkout v2.0-dev
git pull origin v2.0-dev
git checkout -b feature/new-feature

# 2. 开发和测试
# 编写代码
vim sync_log_parser/new_module.py

# 运行测试
pytest tests/unit/test_new_module.py -v

# 代码质量检查
make lint

# 3. 提交代码
git add .
git commit -m "feat(module): add new feature"

# 4. 推送和创建PR
git push origin feature/new-feature
# 在GitHub上创建Pull Request

# 5. 合并到开发分支
git checkout v2.0-dev
git merge feature/new-feature
git push origin v2.0-dev

# 6. 删除功能分支
git branch -d feature/new-feature
git push origin --delete feature/new-feature
```

## 4. 测试策略

### 4.1 测试框架配置

#### pytest.ini
```ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    --strict-markers
    --strict-config
    --verbose
    --tb=short
    --cov=sync_log_parser
    --cov-report=term-missing
    --cov-report=html:htmlcov
    --cov-report=xml:coverage.xml
    --cov-fail-under=80
markers =
    unit: Unit tests
    integration: Integration tests
    slow: Slow tests
    database: Database tests
    service: Service tests
```

#### conftest.py
```python
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock

from sync_log_parser.config.manager import ConfigManager
from sync_log_parser.database.manager import DatabaseManager

@pytest.fixture
def temp_dir():
    """创建临时目录"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)

@pytest.fixture
def config_manager(temp_dir):
    """配置管理器fixture"""
    config_dir = temp_dir / "config"
    config_dir.mkdir()
    
    # 创建测试配置文件
    config_file = config_dir / "config.conf"
    config_file.write_text("""
[service]
user = sync-parser
group = sync-parser

[monitoring]
watch_directory = /tmp/test_watch
backup_directory = /tmp/test_backup
check_interval = 1
    """)
    
    return ConfigManager(str(config_dir))

@pytest.fixture
def mock_database():
    """模拟数据库连接"""
    mock_db = Mock(spec=DatabaseManager)
    mock_db.connect.return_value = True
    mock_db.execute.return_value = True
    return mock_db

@pytest.fixture(scope="session")
def test_database():
    """测试数据库"""
    # 设置测试数据库连接
    db_config = {
        'host': 'localhost',
        'port': 3306,
        'user': 'sync_parser_test',
        'password': 'test_password_123',
        'database': 'obs_logs_test'
    }
    
    db_manager = DatabaseManager(db_config)
    db_manager.create_tables()
    
    yield db_manager
    
    # 清理测试数据
    db_manager.drop_tables()
    db_manager.close()
```

### 4.2 单元测试

#### 配置管理测试
```python
# tests/unit/test_config.py
import pytest
from pathlib import Path

from sync_log_parser.config.manager import ConfigManager
from sync_log_parser.config.validator import ConfigValidator

class TestConfigManager:
    """配置管理器测试"""
    
    def test_load_config(self, config_manager):
        """测试配置加载"""
        config = config_manager.load_config('config.conf')
        assert config is not None
        assert 'service' in config
        assert config['service']['user'] == 'sync-parser'
    
    def test_validate_config(self, config_manager):
        """测试配置验证"""
        validator = ConfigValidator()
        config = config_manager.load_config('config.conf')
        
        result = validator.validate(config)
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_invalid_config(self, temp_dir):
        """测试无效配置"""
        config_dir = temp_dir / "config"
        config_dir.mkdir()
        
        # 创建无效配置文件
        config_file = config_dir / "invalid.conf"
        config_file.write_text("""
[service]
user = 
port = invalid_port
        """)
        
        config_manager = ConfigManager(str(config_dir))
        validator = ConfigValidator()
        
        config = config_manager.load_config('invalid.conf')
        result = validator.validate(config)
        
        assert not result.is_valid
        assert len(result.errors) > 0
```

#### 数据库测试
```python
# tests/unit/test_database.py
import pytest
from unittest.mock import Mock, patch

from sync_log_parser.database.manager import DatabaseManager
from sync_log_parser.database.models import File, Content

class TestDatabaseManager:
    """数据库管理器测试"""
    
    def test_connection(self, mock_database):
        """测试数据库连接"""
        assert mock_database.connect() is True
    
    @patch('sync_log_parser.database.manager.pymysql.connect')
    def test_real_connection(self, mock_connect):
        """测试真实数据库连接"""
        mock_conn = Mock()
        mock_connect.return_value = mock_conn
        
        db_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'test_user',
            'password': 'test_pass',
            'database': 'test_db'
        }
        
        db_manager = DatabaseManager(db_config)
        result = db_manager.connect()
        
        assert result is True
        mock_connect.assert_called_once()
    
    def test_insert_file(self, test_database):
        """测试文件记录插入"""
        file_data = {
            'filename': 'test.log',
            'filepath': '/tmp/test.log',
            'filesize': 1024,
            'created_time': '2024-01-01 00:00:00',
            'modified_time': '2024-01-01 00:00:00'
        }
        
        file_id = test_database.insert_file(file_data)
        assert file_id is not None
        assert file_id > 0
    
    def test_insert_content(self, test_database):
        """测试内容记录插入"""
        # 先插入文件记录
        file_data = {
            'filename': 'test.log',
            'filepath': '/tmp/test.log',
            'filesize': 1024,
            'created_time': '2024-01-01 00:00:00',
            'modified_time': '2024-01-01 00:00:00'
        }
        file_id = test_database.insert_file(file_data)
        
        # 插入内容记录
        content_data = {
            'file_id': file_id,
            'content': 'Test log content',
            'line_number': 1,
            'raw_line': 'Test log content'
        }
        
        content_id = test_database.insert_content(content_data)
        assert content_id is not None
        assert content_id > 0
```

### 4.3 集成测试

#### 端到端测试
```python
# tests/integration/test_end_to_end.py
import pytest
import time
import tempfile
from pathlib import Path

from sync_log_parser.main import SyncLogParser
from sync_log_parser.config.manager import ConfigManager

class TestEndToEnd:
    """端到端测试"""
    
    @pytest.fixture
    def test_environment(self, temp_dir, test_database):
        """设置测试环境"""
        # 创建测试目录
        watch_dir = temp_dir / "watch"
        backup_dir = temp_dir / "backup"
        config_dir = temp_dir / "config"
        
        watch_dir.mkdir()
        backup_dir.mkdir()
        config_dir.mkdir()
        
        # 创建配置文件
        config_file = config_dir / "config.conf"
        config_file.write_text(f"""
[service]
user = sync-parser
group = sync-parser

[monitoring]
watch_directory = {watch_dir}
backup_directory = {backup_dir}
check_interval = 1

[database]
host = localhost
port = 3306
user = sync_parser_test
password = test_password_123
database = obs_logs_test
        """)
        
        return {
            'watch_dir': watch_dir,
            'backup_dir': backup_dir,
            'config_dir': config_dir,
            'database': test_database
        }
    
    def test_file_processing_workflow(self, test_environment):
        """测试完整的文件处理流程"""
        env = test_environment
        
        # 初始化解析器
        config_manager = ConfigManager(str(env['config_dir']))
        parser = SyncLogParser(config_manager)
        
        # 创建测试日志文件
        test_log = env['watch_dir'] / 'test.log'
        test_log.write_text("""
2024-01-01 00:00:01 INFO Test log line 1
2024-01-01 00:00:02 ERROR Test log line 2
2024-01-01 00:00:03 DEBUG Test log line 3
        """)
        
        # 启动解析器（非阻塞）
        parser.start_monitoring()
        
        # 等待文件处理
        time.sleep(2)
        
        # 验证文件已被处理
        files = env['database'].get_files()
        assert len(files) == 1
        assert files[0]['filename'] == 'test.log'
        
        # 验证内容已被解析
        contents = env['database'].get_contents(files[0]['id'])
        assert len(contents) == 3
        
        # 验证备份文件存在
        backup_files = list(env['backup_dir'].glob('*.log'))
        assert len(backup_files) == 1
        
        # 停止解析器
        parser.stop_monitoring()
    
    def test_service_lifecycle(self, test_environment):
        """测试服务生命周期"""
        env = test_environment
        
        config_manager = ConfigManager(str(env['config_dir']))
        parser = SyncLogParser(config_manager)
        
        # 测试启动
        assert parser.start() is True
        assert parser.is_running() is True
        
        # 测试重载配置
        assert parser.reload_config() is True
        
        # 测试停止
        assert parser.stop() is True
        assert parser.is_running() is False
```

### 4.4 性能测试

```python
# tests/performance/test_performance.py
import pytest
import time
import threading
from pathlib import Path

class TestPerformance:
    """性能测试"""
    
    def test_file_processing_speed(self, test_environment):
        """测试文件处理速度"""
        env = test_environment
        
        # 创建大文件
        large_log = env['watch_dir'] / 'large.log'
        with large_log.open('w') as f:
            for i in range(10000):
                f.write(f"2024-01-01 00:00:{i:02d} INFO Test log line {i}\n")
        
        config_manager = ConfigManager(str(env['config_dir']))
        parser = SyncLogParser(config_manager)
        
        start_time = time.time()
        parser.process_file(str(large_log))
        end_time = time.time()
        
        processing_time = end_time - start_time
        lines_per_second = 10000 / processing_time
        
        # 要求处理速度 > 1000行/秒
        assert lines_per_second > 1000
    
    def test_memory_usage(self, test_environment):
        """测试内存使用"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        env = test_environment
        config_manager = ConfigManager(str(env['config_dir']))
        parser = SyncLogParser(config_manager)
        
        # 处理多个文件
        for i in range(100):
            test_log = env['watch_dir'] / f'test_{i}.log'
            test_log.write_text("\n".join([
                f"2024-01-01 00:00:{j:02d} INFO Test log line {j}"
                for j in range(100)
            ]))
            parser.process_file(str(test_log))
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # 内存增长不应超过100MB
        assert memory_increase < 100 * 1024 * 1024
```

## 5. 构建和部署

### 5.1 构建配置

#### Makefile
```makefile
.PHONY: help install dev-install test lint format clean build package

# 默认目标
help:
	@echo "Available targets:"
	@echo "  install     - Install production dependencies"
	@echo "  dev-install - Install development dependencies"
	@echo "  test        - Run all tests"
	@echo "  lint        - Run code quality checks"
	@echo "  format      - Format code"
	@echo "  clean       - Clean build artifacts"
	@echo "  build       - Build package"
	@echo "  package     - Build deb package"

# 安装依赖
install:
	pip install -r requirements.txt

dev-install:
	pip install -r requirements-dev.txt
	pre-commit install

# 测试
test:
	pytest tests/ -v --cov=sync_log_parser

test-unit:
	pytest tests/unit/ -v

test-integration:
	pytest tests/integration/ -v

test-performance:
	pytest tests/performance/ -v

# 代码质量
lint:
	flake8 sync_log_parser/
	mypy sync_log_parser/
	pylint sync_log_parser/
	bandit -r sync_log_parser/

format:
	black sync_log_parser/ tests/
	isort sync_log_parser/ tests/

# 清理
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf htmlcov/
	rm -rf .coverage
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# 构建
build: clean
	python setup.py sdist bdist_wheel

# 打包
package: build
	./scripts/build-deb.sh

# 发布
release: package
	twine upload dist/*
```

#### setup.py
```python
from setuptools import setup, find_packages
from pathlib import Path

# 读取README
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

# 读取requirements
with open('requirements.txt') as f:
    requirements = f.read().splitlines()

setup(
    name="sync-log-parser",
    version="2.0.0",
    author="qiuchengan",
    author_email="qiuchengan@example.com",
    description="A high-performance log parsing and storage system",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/qiuchengan/resolve-log-mysql",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Topic :: System :: Logging",
        "Topic :: System :: Monitoring",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=6.2.0",
            "pytest-cov>=2.12.0",
            "black>=21.5.0",
            "flake8>=3.9.0",
            "mypy>=0.910",
        ]
    },
    entry_points={
        "console_scripts": [
            "sync-log-parser=sync_log_parser.main:main",
            "sync-log-parser-health-check=sync_log_parser.health.checker:main",
        ]
    },
    include_package_data=True,
    package_data={
        "sync_log_parser": [
            "config/templates/*.conf",
            "systemd/*.service",
        ]
    },
)
```

### 5.2 deb包构建

#### scripts/build-deb.sh
```bash
#!/bin/bash
set -e

# 构建deb包脚本

PACKAGE_NAME="sync-log-parser"
VERSION="2.0.0"
ARCH="amd64"
BUILD_DIR="build/deb"
PACKAGE_DIR="${BUILD_DIR}/${PACKAGE_NAME}_${VERSION}_${ARCH}"

echo "Building deb package for ${PACKAGE_NAME} v${VERSION}..."

# 清理构建目录
rm -rf ${BUILD_DIR}
mkdir -p ${PACKAGE_DIR}

# 创建目录结构
mkdir -p ${PACKAGE_DIR}/DEBIAN
mkdir -p ${PACKAGE_DIR}/etc/sync-log-parser
mkdir -p ${PACKAGE_DIR}/usr/bin
mkdir -p ${PACKAGE_DIR}/usr/lib/python3/dist-packages
mkdir -p ${PACKAGE_DIR}/lib/systemd/system
mkdir -p ${PACKAGE_DIR}/var/log/sync-log-parser
mkdir -p ${PACKAGE_DIR}/var/lib/sync-log-parser
mkdir -p ${PACKAGE_DIR}/usr/share/doc/sync-log-parser

# 复制DEBIAN控制文件
cp packaging/debian/* ${PACKAGE_DIR}/DEBIAN/

# 复制配置文件
cp packaging/config/* ${PACKAGE_DIR}/etc/sync-log-parser/

# 复制systemd服务文件
cp packaging/systemd/sync-log-parser.service ${PACKAGE_DIR}/lib/systemd/system/

# 复制Python包
cp -r sync_log_parser ${PACKAGE_DIR}/usr/lib/python3/dist-packages/

# 创建可执行文件
cat > ${PACKAGE_DIR}/usr/bin/sync-log-parser << 'EOF'
#!/usr/bin/env python3
import sys
sys.path.insert(0, '/usr/lib/python3/dist-packages')
from sync_log_parser.main import main
if __name__ == '__main__':
    main()
EOF
chmod +x ${PACKAGE_DIR}/usr/bin/sync-log-parser

# 创建健康检查脚本
cp scripts/health-check.sh ${PACKAGE_DIR}/usr/bin/sync-log-parser-health-check
chmod +x ${PACKAGE_DIR}/usr/bin/sync-log-parser-health-check

# 复制文档
cp README.md ${PACKAGE_DIR}/usr/share/doc/sync-log-parser/
cp CHANGELOG.md ${PACKAGE_DIR}/usr/share/doc/sync-log-parser/
cp LICENSE ${PACKAGE_DIR}/usr/share/doc/sync-log-parser/

# 设置权限
find ${PACKAGE_DIR} -type f -exec chmod 644 {} \;
find ${PACKAGE_DIR} -type d -exec chmod 755 {} \;
chmod 755 ${PACKAGE_DIR}/usr/bin/*
chmod 755 ${PACKAGE_DIR}/DEBIAN/preinst
chmod 755 ${PACKAGE_DIR}/DEBIAN/postinst
chmod 755 ${PACKAGE_DIR}/DEBIAN/prerm
chmod 755 ${PACKAGE_DIR}/DEBIAN/postrm

# 构建deb包
dpkg-deb --build ${PACKAGE_DIR}

# 移动到dist目录
mkdir -p dist
mv ${BUILD_DIR}/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb dist/

echo "deb package built successfully: dist/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"

# 验证包
echo "Package information:"
dpkg-deb --info dist/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb

echo "Package contents:"
dpkg-deb --contents dist/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb
```

### 5.3 Docker支持

#### Dockerfile
```dockerfile
FROM ubuntu:20.04

# 设置环境变量
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    mysql-client \
    systemd \
    && rm -rf /var/lib/apt/lists/*

# 创建应用用户
RUN useradd --system --group --home /var/lib/sync-log-parser \
    --no-create-home --shell /bin/false sync-parser

# 创建目录
RUN mkdir -p /etc/sync-log-parser \
    /var/log/sync-log-parser \
    /var/lib/sync-log-parser \
    /usr/lib/python3/dist-packages

# 复制应用代码
COPY sync_log_parser /usr/lib/python3/dist-packages/sync_log_parser
COPY requirements.txt /tmp/

# 安装Python依赖
RUN pip3 install --no-cache-dir -r /tmp/requirements.txt

# 复制配置文件
COPY packaging/config/* /etc/sync-log-parser/

# 复制启动脚本
COPY scripts/docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# 设置权限
RUN chown -R sync-parser:sync-parser /var/log/sync-log-parser /var/lib/sync-log-parser
RUN chmod 750 /etc/sync-log-parser
RUN chmod 640 /etc/sync-log-parser/*.conf

# 暴露健康检查端口（如果需要）
EXPOSE 8080

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python3 -c "from sync_log_parser.health.checker import main; main()" || exit 1

# 切换用户
USER sync-parser

# 设置工作目录
WORKDIR /var/lib/sync-log-parser

# 启动命令
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["python3", "-m", "sync_log_parser.main", "--daemon"]
```

#### docker-compose.yml
```yaml
version: '3.8'

services:
  sync-log-parser:
    build: .
    container_name: sync-log-parser
    restart: unless-stopped
    depends_on:
      - mysql
    environment:
      - DB_HOST=mysql
      - DB_PORT=3306
      - DB_USER=sync_parser
      - DB_PASSWORD=secure_password
      - DB_NAME=obs_logs
    volumes:
      - ./logs:/var/lib/sync-log-parser/watch
      - ./backup:/var/lib/sync-log-parser/backup
      - sync_logs:/var/log/sync-log-parser
    networks:
      - sync-network

  mysql:
    image: mysql:8.0
    container_name: sync-mysql
    restart: unless-stopped
    environment:
      - MYSQL_ROOT_PASSWORD=root_password
      - MYSQL_DATABASE=obs_logs
      - MYSQL_USER=sync_parser
      - MYSQL_PASSWORD=secure_password
    volumes:
      - mysql_data:/var/lib/mysql
      - ./scripts/init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "3306:3306"
    networks:
      - sync-network

volumes:
  mysql_data:
  sync_logs:

networks:
  sync-network:
    driver: bridge
```

## 6. 持续集成

### 6.1 GitHub Actions

#### .github/workflows/ci.yml
```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [ main, v2.0-dev ]
  pull_request:
    branches: [ main, v2.0-dev ]
  release:
    types: [ published ]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.8, 3.9, '3.10']
    
    services:
      mysql:
        image: mysql:8.0
        env:
          MYSQL_ROOT_PASSWORD: root
          MYSQL_DATABASE: obs_logs_test
          MYSQL_USER: sync_parser_test
          MYSQL_PASSWORD: test_password
        ports:
          - 3306:3306
        options: --health-cmd="mysqladmin ping" --health-interval=10s --health-timeout=5s --health-retries=3
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Cache pip packages
      uses: actions/cache@v3
      with:
        path: ~/.cache/pip
        key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements*.txt') }}
        restore-keys: |
          ${{ runner.os }}-pip-
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements-dev.txt
    
    - name: Lint with flake8
      run: |
        flake8 sync_log_parser/ --count --select=E9,F63,F7,F82 --show-source --statistics
        flake8 sync_log_parser/ --count --exit-zero --max-complexity=10 --max-line-length=88 --statistics
    
    - name: Type check with mypy
      run: mypy sync_log_parser/
    
    - name: Security check with bandit
      run: bandit -r sync_log_parser/
    
    - name: Test with pytest
      run: |
        pytest tests/ --cov=sync_log_parser --cov-report=xml
      env:
        DB_HOST: localhost
        DB_PORT: 3306
        DB_USER: sync_parser_test
        DB_PASSWORD: test_password
        DB_NAME: obs_logs_test
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        flags: unittests
        name: codecov-umbrella

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: 3.8
    
    - name: Install build dependencies
      run: |
        python -m pip install --upgrade pip
        pip install build twine
    
    - name: Build package
      run: python -m build
    
    - name: Build deb package
      run: |
        sudo apt-get update
        sudo apt-get install -y dpkg-dev
        ./scripts/build-deb.sh
    
    - name: Upload artifacts
      uses: actions/upload-artifact@v3
      with:
        name: packages
        path: |
          dist/*.whl
          dist/*.tar.gz
          dist/*.deb

  release:
    needs: build
    runs-on: ubuntu-latest
    if: github.event_name == 'release'
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Download artifacts
      uses: actions/download-artifact@v3
      with:
        name: packages
        path: dist/
    
    - name: Publish to PyPI
      uses: pypa/gh-action-pypi-publish@release/v1
      with:
        password: ${{ secrets.PYPI_API_TOKEN }}
    
    - name: Upload release assets
      uses: softprops/action-gh-release@v1
      with:
        files: |
          dist/*.whl
          dist/*.tar.gz
          dist/*.deb
      env:
        GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

## 7. 开发最佳实践

### 7.1 代码组织

- **单一职责原则**: 每个模块只负责一个功能
- **依赖注入**: 通过构造函数注入依赖
- **接口抽象**: 定义清晰的接口和抽象类
- **错误处理**: 统一的异常处理机制
- **日志记录**: 详细的日志记录和监控

### 7.2 性能优化

- **批量处理**: 数据库操作使用批量插入
- **连接池**: 数据库连接池管理
- **异步处理**: 文件监控和处理异步化
- **内存管理**: 及时释放大对象
- **缓存策略**: 合理使用缓存减少重复计算

### 7.3 安全考虑

- **输入验证**: 严格验证所有输入数据
- **SQL注入防护**: 使用参数化查询
- **权限控制**: 最小权限原则
- **敏感信息**: 加密存储敏感配置
- **审计日志**: 记录所有重要操作

### 7.4 监控和诊断

- **健康检查**: 定期检查系统状态
- **性能指标**: 收集关键性能指标
- **错误追踪**: 详细的错误信息和堆栈
- **资源监控**: CPU、内存、磁盘使用监控
- **业务指标**: 文件处理速度、成功率等

## 8. 总结

Sync日志解析系统v2.0的开发指南提供了完整的开发环境搭建、代码组织、测试策略、构建部署和持续集成的解决方案。通过遵循这些开发规范和最佳实践，可以确保：

### 8.1 开发效率
- **标准化环境**: 统一的开发环境和工具链
- **自动化流程**: 自动化测试、构建和部署
- **清晰文档**: 完整的开发文档和API说明
- **代码质量**: 严格的代码质量检查和规范

### 8.2 系统质量
- **全面测试**: 单元测试、集成测试、性能测试
- **持续集成**: 自动化的CI/CD流程
- **质量保证**: 代码审查和质量门禁
- **监控体系**: 完善的监控和诊断机制

### 8.3 可维护性
- **模块化设计**: 清晰的模块分离和接口定义
- **文档完整**: 详细的开发和部署文档
- **版本管理**: 规范的版本控制和发布流程
- **向后兼容**: 平滑的升级和迁移机制

通过这套完整的开发体系，v2.0版本将具备企业级软件的开发和维护标准，为长期的项目发展奠定坚实基础。