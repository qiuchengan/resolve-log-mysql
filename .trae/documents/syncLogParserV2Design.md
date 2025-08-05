# Sync日志解析系统 v2.0 设计文档

## 1. 版本概述

### 1.1 升级目标
Sync日志解析系统v2.0版本将从单机应用升级为标准的Linux系统服务，提供企业级的部署和运维体验。

### 1.2 核心改进
- **服务化架构**：基于systemd的系统服务
- **标准化部署**：deb安装包，符合Debian/Ubuntu包管理规范
- **规范化目录**：遵循Linux文件系统层次标准(FHS)
- **双重日志系统**：服务日志 + 应用日志分离
- **企业级运维**：完整的安装、配置、监控、卸载流程

### 1.3 技术价值
- 降低部署复杂度，一键安装配置
- 提升系统稳定性和可维护性
- 符合Linux系统管理最佳实践
- 支持企业级监控和日志管理

## 2. 架构设计

### 2.1 服务化架构

```mermaid
graph TD
    A[systemd] --> B[sync-log-parser.service]
    B --> C[Python主进程]
    C --> D[文件监控模块]
    C --> E[日志解析模块]
    C --> F[数据库模块]
    C --> G[日志记录模块]
    
    H[/etc/sync-log-parser/] --> C
    I[/var/log/sync-log-parser/] --> G
    J[/var/lib/sync-log-parser/] --> C
    
    subgraph "系统目录"
        H
        I
        J
    end
    
    subgraph "核心服务"
        B
        C
        D
        E
        F
        G
    end
```

### 2.2 目录结构设计

| 目录路径 | 用途 | 权限 | 说明 |
|---------|------|------|------|
| `/etc/sync-log-parser/` | 配置文件 | 644 | 系统配置目录 |
| `/var/log/sync-log-parser/` | 日志文件 | 644 | 应用日志目录 |
| `/var/lib/sync-log-parser/` | 数据文件 | 755 | 运行时数据目录 |
| `/usr/bin/sync-log-parser` | 主程序 | 755 | 可执行文件 |
| `/usr/lib/python3/dist-packages/sync_log_parser/` | 程序库 | 644 | Python包目录 |
| `/lib/systemd/system/sync-log-parser.service` | 服务配置 | 644 | systemd服务文件 |

### 2.3 进程架构

```mermaid
graph LR
    A[systemd] --> B[sync-log-parser主进程]
    B --> C[配置管理器]
    B --> D[日志管理器]
    B --> E[文件监控器]
    B --> F[数据库管理器]
    
    C --> G[/etc/sync-log-parser/config.conf]
    D --> H[/var/log/sync-log-parser/service.log]
    D --> I[/var/log/sync-log-parser/application.log]
    E --> J[监控目录]
    F --> K[MySQL数据库]
```

## 3. 双重日志系统设计

### 3.1 日志分类

#### 服务日志 (service.log)
- **用途**：记录服务启动、停止、重启等系统级事件
- **位置**：`/var/log/sync-log-parser/service.log`
- **格式**：标准syslog格式
- **轮转**：logrotate管理

#### 应用日志 (application.log)
- **用途**：记录文件处理、数据库操作、错误信息等业务逻辑
- **位置**：`/var/log/sync-log-parser/application.log`
- **格式**：纯文本，无颜色代码
- **轮转**：程序内置轮转机制

### 3.2 日志配置

```ini
[logging]
# 服务日志配置
service_log_file = /var/log/sync-log-parser/service.log
service_log_level = INFO
service_log_max_size = 10MB
service_log_backup_count = 5

# 应用日志配置
application_log_file = /var/log/sync-log-parser/application.log
application_log_level = INFO
application_log_max_size = 50MB
application_log_backup_count = 10
application_log_format = text
```

### 3.3 日志管理策略

| 日志类型 | 保留期限 | 轮转策略 | 压缩 | 监控 |
|---------|---------|---------|------|------|
| 服务日志 | 30天 | 每日或10MB | gzip | systemd journal |
| 应用日志 | 90天 | 50MB | gzip | 自定义监控 |

## 4. 配置文件管理

### 4.1 配置文件结构

```
/etc/sync-log-parser/
├── config.conf              # 主配置文件
├── database.conf            # 数据库配置
├── logging.conf             # 日志配置
└── directories.conf         # 目录配置
```

### 4.2 配置文件内容

#### 主配置文件 (/etc/sync-log-parser/config.conf)
```ini
[service]
user = sync-parser
group = sync-parser
pid_file = /var/run/sync-log-parser.pid

[monitoring]
watch_directory = /var/lib/sync-log-parser/watch
backup_directory = /var/lib/sync-log-parser/backup
check_interval = 1

[performance]
max_workers = 4
queue_size = 100
memory_limit = 512MB
```

#### 数据库配置 (/etc/sync-log-parser/database.conf)
```ini
[database]
host = localhost
port = 3306
user = sync_parser
password_file = /etc/sync-log-parser/db_password
database = obs_logs
charset = utf8mb4
pool_size = 10
max_overflow = 20
```

### 4.3 配置管理特性
- **安全性**：敏感信息（密码）单独文件存储
- **模块化**：按功能分离配置文件
- **验证**：配置文件语法和逻辑验证
- **热重载**：支持配置文件动态重载

## 5. systemd服务设计

### 5.1 服务文件 (sync-log-parser.service)

```ini
[Unit]
Description=Sync Log Parser Service
Documentation=https://github.com/qiuchengan/resolve-log-mysql
After=network.target mysql.service
Wants=mysql.service
Requires=network.target

[Service]
Type=simple
User=sync-parser
Group=sync-parser
ExecStart=/usr/bin/sync-log-parser --daemon
ExecReload=/bin/kill -HUP $MAINPID
ExecStop=/bin/kill -TERM $MAINPID
Restart=always
RestartSec=10
KillMode=mixed
KillSignal=SIGTERM
TimeoutStopSec=30

# 安全设置
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/log/sync-log-parser /var/lib/sync-log-parser

# 资源限制
LimitNOFILE=65536
LimitNPROC=4096

# 环境变量
Environment=PYTHONPATH=/usr/lib/python3/dist-packages
EnvironmentFile=-/etc/sync-log-parser/environment

[Install]
WantedBy=multi-user.target
```

### 5.2 服务管理命令

```bash
# 启动服务
sudo systemctl start sync-log-parser

# 停止服务
sudo systemctl stop sync-log-parser

# 重启服务
sudo systemctl restart sync-log-parser

# 重载配置
sudo systemctl reload sync-log-parser

# 查看状态
sudo systemctl status sync-log-parser

# 开机自启
sudo systemctl enable sync-log-parser

# 查看日志
sudo journalctl -u sync-log-parser -f
```

## 6. deb安装包设计

### 6.1 包结构

```
sync-log-parser_2.0.0_amd64.deb
├── DEBIAN/
│   ├── control              # 包信息
│   ├── preinst             # 安装前脚本
│   ├── postinst            # 安装后脚本
│   ├── prerm               # 卸载前脚本
│   ├── postrm              # 卸载后脚本
│   └── conffiles           # 配置文件列表
├── etc/
│   └── sync-log-parser/
│       ├── config.conf
│       ├── database.conf
│       ├── logging.conf
│       └── directories.conf
├── usr/
│   ├── bin/
│   │   └── sync-log-parser
│   ├── lib/
│   │   └── python3/
│   │       └── dist-packages/
│   │           └── sync_log_parser/
│   └── share/
│       ├── doc/
│       │   └── sync-log-parser/
│       └── man/
│           └── man1/
│               └── sync-log-parser.1.gz
├── lib/
│   └── systemd/
│       └── system/
│           └── sync-log-parser.service
└── var/
    ├── lib/
    │   └── sync-log-parser/
    └── log/
        └── sync-log-parser/
```

### 6.2 包信息 (DEBIAN/control)

```
Package: sync-log-parser
Version: 2.0.0
Section: utils
Priority: optional
Architecture: amd64
Depends: python3 (>= 3.8), python3-pymysql, python3-watchdog, python3-colorama, mysql-client
Maintainer: qiuchengan <qiuchengan@example.com>
Description: Sync Log Parser Service
 A high-performance log parsing and storage system that monitors
 log files in real-time and stores parsed data to MySQL database.
 .
 This package provides a systemd service for automated log processing
 with enterprise-grade reliability and monitoring capabilities.
Homepage: https://github.com/qiuchengan/resolve-log-mysql
```

### 6.3 安装脚本

#### 安装前脚本 (preinst)
```bash
#!/bin/bash
set -e

# 创建系统用户
if ! getent passwd sync-parser >/dev/null; then
    adduser --system --group --home /var/lib/sync-log-parser \
            --no-create-home --disabled-login \
            --gecos "Sync Log Parser Service" sync-parser
fi

# 停止旧版本服务（如果存在）
if systemctl is-active --quiet sync-log-parser 2>/dev/null; then
    systemctl stop sync-log-parser
fi
```

#### 安装后脚本 (postinst)
```bash
#!/bin/bash
set -e

case "$1" in
    configure)
        # 设置目录权限
        chown -R sync-parser:sync-parser /var/lib/sync-log-parser
        chown -R sync-parser:sync-parser /var/log/sync-log-parser
        chmod 755 /var/lib/sync-log-parser
        chmod 755 /var/log/sync-log-parser
        
        # 设置配置文件权限
        chown root:sync-parser /etc/sync-log-parser
        chmod 750 /etc/sync-log-parser
        chmod 640 /etc/sync-log-parser/*.conf
        
        # 重载systemd配置
        systemctl daemon-reload
        
        # 启用服务
        systemctl enable sync-log-parser
        
        echo "Sync Log Parser installed successfully."
        echo "Configure /etc/sync-log-parser/database.conf and start with:"
        echo "  sudo systemctl start sync-log-parser"
        ;;
esac
```

## 7. 安装和卸载流程

### 7.1 安装流程

```mermaid
flowchart TD
    A[下载deb包] --> B[dpkg -i安装]
    B --> C[preinst: 创建用户]
    C --> D[解压文件到系统目录]
    D --> E[postinst: 设置权限]
    E --> F[systemctl daemon-reload]
    F --> G[systemctl enable]
    G --> H[配置数据库连接]
    H --> I[systemctl start]
    I --> J[验证服务状态]
```

### 7.2 卸载流程

```mermaid
flowchart TD
    A[apt remove] --> B[prerm: 停止服务]
    B --> C[删除程序文件]
    C --> D[postrm: 清理用户]
    D --> E[保留配置文件]
    E --> F[apt purge清理配置]
```

### 7.3 升级流程

```mermaid
flowchart TD
    A[新版本deb包] --> B[备份配置文件]
    B --> C[停止旧版本服务]
    C --> D[安装新版本]
    D --> E[迁移配置文件]
    E --> F[启动新版本服务]
    F --> G[验证升级结果]
```

## 8. 监控和运维

### 8.1 健康检查

```bash
#!/bin/bash
# /usr/bin/sync-log-parser-health-check

# 检查服务状态
if ! systemctl is-active --quiet sync-log-parser; then
    echo "ERROR: Service is not running"
    exit 1
fi

# 检查进程
if ! pgrep -f sync-log-parser >/dev/null; then
    echo "ERROR: Process not found"
    exit 1
fi

# 检查日志文件
if [ ! -f /var/log/sync-log-parser/application.log ]; then
    echo "ERROR: Application log not found"
    exit 1
fi

# 检查数据库连接
if ! /usr/bin/sync-log-parser --test-db >/dev/null 2>&1; then
    echo "ERROR: Database connection failed"
    exit 1
fi

echo "OK: All checks passed"
exit 0
```

### 8.2 性能监控

| 监控指标 | 阈值 | 检查方式 | 告警级别 |
|---------|------|---------|----------|
| CPU使用率 | >80% | top/htop | Warning |
| 内存使用率 | >512MB | ps aux | Warning |
| 磁盘使用率 | >90% | df -h | Critical |
| 日志文件大小 | >100MB | ls -lh | Info |
| 数据库连接 | 失败 | 连接测试 | Critical |
| 文件处理延迟 | >60s | 业务监控 | Warning |

### 8.3 日志轮转配置

```bash
# /etc/logrotate.d/sync-log-parser
/var/log/sync-log-parser/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 sync-parser sync-parser
    postrotate
        systemctl reload sync-log-parser
    endscript
}
```

## 9. 安全设计

### 9.1 用户权限
- **运行用户**：sync-parser（非特权用户）
- **文件权限**：最小权限原则
- **网络访问**：仅数据库连接
- **系统调用**：受限的系统调用

### 9.2 文件权限

| 路径 | 所有者 | 权限 | 说明 |
|------|--------|------|------|
| `/etc/sync-log-parser/` | root:sync-parser | 750 | 配置目录 |
| `/etc/sync-log-parser/*.conf` | root:sync-parser | 640 | 配置文件 |
| `/var/log/sync-log-parser/` | sync-parser:sync-parser | 755 | 日志目录 |
| `/var/lib/sync-log-parser/` | sync-parser:sync-parser | 755 | 数据目录 |
| `/usr/bin/sync-log-parser` | root:root | 755 | 可执行文件 |

### 9.3 网络安全
- 数据库连接加密（SSL/TLS）
- 密码文件单独存储
- 防止SQL注入攻击
- 连接池限制

## 10. 兼容性和依赖

### 10.1 系统要求
- **操作系统**：Ubuntu 18.04+ / Debian 10+
- **Python版本**：Python 3.8+
- **数据库**：MySQL 8.0+ / MariaDB 10.3+
- **系统服务**：systemd

### 10.2 依赖包
- python3 (>= 3.8)
- python3-pymysql
- python3-watchdog
- python3-colorama
- mysql-client

### 10.3 可选依赖
- logrotate（日志轮转）
- monit（进程监控）
- prometheus-node-exporter（指标收集）

## 11. 迁移指南

### 11.1 从v1.0升级

1. **备份数据**
   ```bash
   # 备份配置文件
   cp config.ini /tmp/sync-parser-config-backup.ini
   
   # 备份数据库
   mysqldump obs_logs > /tmp/obs_logs_backup.sql
   ```

2. **安装v2.0**
   ```bash
   # 下载并安装deb包
   wget https://github.com/qiuchengan/resolve-log-mysql/releases/download/v2.0.0/sync-log-parser_2.0.0_amd64.deb
   sudo dpkg -i sync-log-parser_2.0.0_amd64.deb
   ```

3. **迁移配置**
   ```bash
   # 转换配置文件格式
   /usr/bin/sync-log-parser-migrate-config /tmp/sync-parser-config-backup.ini
   ```

4. **启动服务**
   ```bash
   sudo systemctl start sync-log-parser
   sudo systemctl status sync-log-parser
   ```

### 11.2 配置迁移工具

```python
#!/usr/bin/env python3
# /usr/bin/sync-log-parser-migrate-config

import configparser
import sys
from pathlib import Path

def migrate_config(old_config_path):
    """迁移v1.0配置到v2.0格式"""
    old_config = configparser.ConfigParser()
    old_config.read(old_config_path)
    
    # 生成新配置文件
    # ... 配置转换逻辑
    
    print("配置迁移完成")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: sync-log-parser-migrate-config <old_config_file>")
        sys.exit(1)
    
    migrate_config(sys.argv[1])
```

## 12. 开发和测试

### 12.1 开发环境

```bash
# 克隆代码
git clone https://github.com/qiuchengan/resolve-log-mysql.git
cd resolve-log-mysql

# 切换到v2.0分支
git checkout v2.0-dev

# 安装开发依赖
pip install -r requirements-dev.txt

# 运行测试
python -m pytest tests/

# 构建deb包
./scripts/build-deb.sh
```

### 12.2 测试策略

| 测试类型 | 覆盖范围 | 工具 | 频率 |
|---------|---------|------|------|
| 单元测试 | 核心模块 | pytest | 每次提交 |
| 集成测试 | 服务交互 | docker-compose | 每日构建 |
| 系统测试 | 完整流程 | 虚拟机 | 发布前 |
| 性能测试 | 负载压力 | locust | 发布前 |
| 安全测试 | 权限检查 | 手动测试 | 发布前 |

### 12.3 CI/CD流程

```mermaid
flowchart LR
    A[代码提交] --> B[单元测试]
    B --> C[代码质量检查]
    C --> D[构建deb包]
    D --> E[集成测试]
    E --> F[安全扫描]
    F --> G[发布到仓库]
```

## 13. 发布计划

### 13.1 里程碑

| 阶段 | 时间 | 目标 | 交付物 |
|------|------|------|--------|
| 设计阶段 | Week 1 | 完成架构设计 | 设计文档 |
| 开发阶段 | Week 2-4 | 核心功能开发 | 代码实现 |
| 测试阶段 | Week 5 | 功能测试 | 测试报告 |
| 打包阶段 | Week 6 | deb包构建 | 安装包 |
| 发布阶段 | Week 7 | 正式发布 | v2.0.0版本 |

### 13.2 版本规划

- **v2.0.0**：基础服务化功能
- **v2.1.0**：性能优化和监控增强
- **v2.2.0**：集群支持和高可用
- **v2.3.0**：Web管理界面

## 14. 总结

Sync日志解析系统v2.0版本通过服务化改造，将显著提升系统的企业级应用能力：

### 14.1 技术优势
- **标准化部署**：符合Linux系统管理规范
- **自动化运维**：systemd服务管理
- **企业级稳定性**：完善的监控和日志体系
- **安全性增强**：最小权限和安全隔离

### 14.2 运维优势
- **一键安装**：deb包自动化部署
- **配置管理**：标准化配置文件结构
- **日志管理**：双重日志系统
- **监控集成**：与系统监控工具集成

### 14.3 用户价值
- **降低部署成本**：从手动部署到自动化安装
- **提升运维效率**：标准化的服务管理
- **增强系统可靠性**：企业级的稳定性保障
- **简化维护工作**：完善的监控和诊断工具

v2.0版本将使Sync日志解析系统真正具备企业级应用的能力，为用户提供专业、可靠的日志处理解决方案。