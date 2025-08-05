# Sync日志解析系统 v2.0 运维手册

## 1. 部署指南

### 1.1 系统要求

#### 硬件要求
| 组件 | 最低配置 | 推荐配置 | 说明 |
|------|---------|---------|------|
| CPU | 2核心 | 4核心 | 支持多线程处理 |
| 内存 | 2GB | 4GB | 缓存和批量处理 |
| 磁盘 | 20GB | 100GB | 日志存储和备份 |
| 网络 | 100Mbps | 1Gbps | 数据库连接 |

#### 软件要求
| 软件 | 版本要求 | 说明 |
|------|---------|------|
| 操作系统 | Ubuntu 18.04+ / Debian 10+ / CentOS 8+ | 支持systemd |
| Python | 3.8+ | 运行环境 |
| MySQL | 8.0+ / MariaDB 10.3+ | 数据存储 |
| systemd | 任意版本 | 服务管理 |

### 1.2 安装部署

#### 方式一：deb包安装（推荐）

```bash
# 1. 下载deb包
wget https://github.com/qiuchengan/resolve-log-mysql/releases/download/v2.0.0/sync-log-parser_2.0.0_amd64.deb

# 2. 安装包
sudo dpkg -i sync-log-parser_2.0.0_amd64.deb

# 3. 修复依赖（如果有）
sudo apt-get install -f

# 4. 验证安装
sync-log-parser --version
systemctl status sync-log-parser
```

#### 方式二：源码安装

```bash
# 1. 克隆代码
git clone https://github.com/qiuchengan/resolve-log-mysql.git
cd resolve-log-mysql
git checkout v2.0.0

# 2. 安装依赖
sudo apt-get update
sudo apt-get install -y python3 python3-pip python3-venv mysql-client

# 3. 创建虚拟环境
python3 -m venv /opt/sync-log-parser/venv
source /opt/sync-log-parser/venv/bin/activate
pip install -r requirements.txt

# 4. 安装程序
sudo python setup.py install

# 5. 创建用户和目录
sudo useradd --system --group --home /var/lib/sync-log-parser sync-parser
sudo mkdir -p /etc/sync-log-parser /var/log/sync-log-parser /var/lib/sync-log-parser
sudo chown sync-parser:sync-parser /var/log/sync-log-parser /var/lib/sync-log-parser

# 6. 复制配置文件
sudo cp packaging/config/* /etc/sync-log-parser/
sudo cp packaging/systemd/sync-log-parser.service /lib/systemd/system/

# 7. 重载systemd
sudo systemctl daemon-reload
sudo systemctl enable sync-log-parser
```

#### 方式三：Docker部署

```bash
# 1. 克隆代码
git clone https://github.com/qiuchengan/resolve-log-mysql.git
cd resolve-log-mysql

# 2. 构建镜像
docker build -t sync-log-parser:2.0.0 .

# 3. 启动服务
docker-compose up -d

# 4. 验证部署
docker-compose ps
docker-compose logs sync-log-parser
```

### 1.3 初始配置

#### 数据库配置

```bash
# 1. 创建数据库和用户
sudo mysql -u root -p << 'EOF'
CREATE DATABASE obs_logs CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'sync_parser'@'localhost' IDENTIFIED BY 'your_secure_password';
GRANT ALL PRIVILEGES ON obs_logs.* TO 'sync_parser'@'localhost';
FLUSH PRIVILEGES;
EOF

# 2. 配置数据库连接
sudo vim /etc/sync-log-parser/database.conf
```

**database.conf 配置示例：**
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
pool_timeout = 30
pool_recycle = 3600
```

```bash
# 3. 创建密码文件
echo 'your_secure_password' | sudo tee /etc/sync-log-parser/db_password
sudo chmod 600 /etc/sync-log-parser/db_password
sudo chown root:sync-parser /etc/sync-log-parser/db_password

# 4. 初始化数据库
sync-log-parser --init-database
```

#### 监控目录配置

```bash
# 1. 创建监控和备份目录
sudo mkdir -p /var/lib/sync-log-parser/watch
sudo mkdir -p /var/lib/sync-log-parser/backup
sudo chown sync-parser:sync-parser /var/lib/sync-log-parser/watch
sudo chown sync-parser:sync-parser /var/lib/sync-log-parser/backup

# 2. 配置目录路径
sudo vim /etc/sync-log-parser/config.conf
```

**config.conf 配置示例：**
```ini
[service]
user = sync-parser
group = sync-parser
pid_file = /var/run/sync-log-parser.pid

[monitoring]
watch_directory = /var/lib/sync-log-parser/watch
backup_directory = /var/lib/sync-log-parser/backup
check_interval = 1
file_patterns = *.log,*.txt
max_file_size = 100MB
max_files = 1000

[performance]
max_workers = 4
queue_size = 1000
memory_limit = 512MB
batch_size = 100
processing_timeout = 300
```

#### 日志配置

```bash
# 配置日志设置
sudo vim /etc/sync-log-parser/logging.conf
```

**logging.conf 配置示例：**
```ini
[logging]
# 服务日志配置
service_log_file = /var/log/sync-log-parser/service.log
service_log_level = INFO
service_log_max_size = 10MB
service_log_backup_count = 5
service_log_format = %(asctime)s [%(levelname)s] %(name)s: %(message)s

# 应用日志配置
application_log_file = /var/log/sync-log-parser/application.log
application_log_level = INFO
application_log_max_size = 50MB
application_log_backup_count = 10
application_log_format = text
application_log_color = false

# 错误日志配置
error_log_file = /var/log/sync-log-parser/error.log
error_log_level = ERROR
error_log_max_size = 20MB
error_log_backup_count = 5
```

### 1.4 启动服务

```bash
# 1. 验证配置
sync-log-parser --validate-config

# 2. 测试数据库连接
sync-log-parser --test-db

# 3. 启动服务
sudo systemctl start sync-log-parser

# 4. 检查状态
sudo systemctl status sync-log-parser

# 5. 查看日志
sudo journalctl -u sync-log-parser -f

# 6. 设置开机自启
sudo systemctl enable sync-log-parser
```

## 2. 配置管理

### 2.1 配置文件结构

```
/etc/sync-log-parser/
├── config.conf              # 主配置文件
├── database.conf            # 数据库配置
├── logging.conf             # 日志配置
├── directories.conf         # 目录配置
├── db_password              # 数据库密码文件
└── environment              # 环境变量文件
```

### 2.2 配置参数详解

#### 主配置文件 (config.conf)

```ini
[service]
# 服务运行用户和组
user = sync-parser
group = sync-parser
# PID文件位置
pid_file = /var/run/sync-log-parser.pid
# 服务描述
description = Sync Log Parser Service

[monitoring]
# 监控目录（支持多个，用逗号分隔）
watch_directory = /var/lib/sync-log-parser/watch
# 备份目录
backup_directory = /var/lib/sync-log-parser/backup
# 检查间隔（秒）
check_interval = 1
# 文件模式匹配
file_patterns = *.log,*.txt,*.out
# 排除模式
exclude_patterns = *.tmp,*.lock
# 最大文件大小
max_file_size = 100MB
# 最大文件数量
max_files = 1000
# 文件稳定时间（秒，文件修改后等待时间）
file_stable_time = 5
# 重复检测
enable_duplicate_detection = true
# 重复检测方式（checksum/size_time）
duplicate_detection_method = checksum

[performance]
# 最大工作线程数
max_workers = 4
# 队列大小
queue_size = 1000
# 内存限制
memory_limit = 512MB
# 批量处理大小
batch_size = 100
# 处理超时时间（秒）
processing_timeout = 300
# 数据库连接超时（秒）
db_timeout = 30
# 文件读取缓冲区大小
read_buffer_size = 8192
# 启用性能监控
enable_performance_monitoring = true

[security]
# 启用文件权限检查
enable_permission_check = true
# 允许的文件权限
allowed_permissions = 644,664,755
# 启用路径验证
enable_path_validation = true
# 允许的路径前缀
allowed_path_prefixes = /var/lib/sync-log-parser,/tmp/sync-logs
```

#### 数据库配置 (database.conf)

```ini
[database]
# 数据库主机
host = localhost
# 数据库端口
port = 3306
# 数据库用户
user = sync_parser
# 密码文件路径
password_file = /etc/sync-log-parser/db_password
# 数据库名称
database = obs_logs
# 字符集
charset = utf8mb4
# 连接池大小
pool_size = 10
# 连接池最大溢出
max_overflow = 20
# 连接池超时
pool_timeout = 30
# 连接回收时间（秒）
pool_recycle = 3600
# 启用SSL
ssl_enable = false
# SSL证书路径
ssl_cert = /etc/ssl/certs/mysql-client-cert.pem
ssl_key = /etc/ssl/private/mysql-client-key.pem
ssl_ca = /etc/ssl/certs/mysql-ca-cert.pem
# 连接重试次数
retry_count = 3
# 重试间隔（秒）
retry_interval = 5
# 启用事务
enable_transaction = true
# 事务隔离级别
transaction_isolation = READ_COMMITTED
```

### 2.3 配置验证

```bash
# 验证所有配置文件
sync-log-parser --validate-config

# 验证特定配置文件
sync-log-parser --validate-config --config-file /etc/sync-log-parser/database.conf

# 显示当前配置
sync-log-parser --show-config

# 测试配置
sync-log-parser --test-config
```

### 2.4 配置热重载

```bash
# 重载配置（不重启服务）
sudo systemctl reload sync-log-parser

# 或者发送SIGHUP信号
sudo kill -HUP $(cat /var/run/sync-log-parser.pid)

# 验证重载结果
sudo journalctl -u sync-log-parser --since "1 minute ago"
```

## 3. 服务管理

### 3.1 systemd服务管理

#### 基本操作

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

# 启用开机自启
sudo systemctl enable sync-log-parser

# 禁用开机自启
sudo systemctl disable sync-log-parser

# 查看服务是否启用
sudo systemctl is-enabled sync-log-parser

# 查看服务是否运行
sudo systemctl is-active sync-log-parser
```

#### 服务状态检查

```bash
# 详细状态信息
sudo systemctl status sync-log-parser -l

# 查看服务日志
sudo journalctl -u sync-log-parser

# 实时查看日志
sudo journalctl -u sync-log-parser -f

# 查看最近的日志
sudo journalctl -u sync-log-parser --since "1 hour ago"

# 查看错误日志
sudo journalctl -u sync-log-parser -p err

# 查看服务启动时间
sudo systemctl show sync-log-parser --property=ActiveEnterTimestamp
```

### 3.2 进程管理

#### 进程信息

```bash
# 查看进程
ps aux | grep sync-log-parser

# 查看进程树
pstree -p $(pgrep sync-log-parser)

# 查看进程详细信息
sudo cat /proc/$(pgrep sync-log-parser)/status

# 查看进程文件描述符
sudo lsof -p $(pgrep sync-log-parser)

# 查看进程网络连接
sudo netstat -tlnp | grep $(pgrep sync-log-parser)
```

#### 信号处理

```bash
# 优雅停止（SIGTERM）
sudo kill -TERM $(cat /var/run/sync-log-parser.pid)

# 重载配置（SIGHUP）
sudo kill -HUP $(cat /var/run/sync-log-parser.pid)

# 日志轮转（SIGUSR1）
sudo kill -USR1 $(cat /var/run/sync-log-parser.pid)

# 状态报告（SIGUSR2）
sudo kill -USR2 $(cat /var/run/sync-log-parser.pid)

# 强制停止（SIGKILL，不推荐）
sudo kill -KILL $(cat /var/run/sync-log-parser.pid)
```

### 3.3 服务依赖管理

#### 检查依赖服务

```bash
# 检查MySQL服务
sudo systemctl status mysql

# 检查网络连接
ping -c 3 localhost
telnet localhost 3306

# 检查磁盘空间
df -h /var/log/sync-log-parser
df -h /var/lib/sync-log-parser

# 检查权限
ls -la /etc/sync-log-parser/
ls -la /var/log/sync-log-parser/
ls -la /var/lib/sync-log-parser/
```

## 4. 监控和告警

### 4.1 健康检查

#### 内置健康检查

```bash
# 运行健康检查
sync-log-parser-health-check

# 详细健康检查
sync-log-parser-health-check --verbose

# 检查特定组件
sync-log-parser-health-check --component database
sync-log-parser-health-check --component filesystem
sync-log-parser-health-check --component memory
```

#### 健康检查脚本

```bash
#!/bin/bash
# /usr/local/bin/sync-parser-health-check.sh

set -e

HEALTH_CHECK_LOG="/var/log/sync-log-parser/health-check.log"
ERROR_COUNT=0

log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $1" | tee -a "$HEALTH_CHECK_LOG"
}

check_service() {
    if ! systemctl is-active --quiet sync-log-parser; then
        log_message "ERROR: Service is not running"
        ((ERROR_COUNT++))
        return 1
    fi
    log_message "OK: Service is running"
    return 0
}

check_process() {
    if ! pgrep -f sync-log-parser >/dev/null; then
        log_message "ERROR: Process not found"
        ((ERROR_COUNT++))
        return 1
    fi
    log_message "OK: Process is running"
    return 0
}

check_database() {
    if ! sync-log-parser --test-db >/dev/null 2>&1; then
        log_message "ERROR: Database connection failed"
        ((ERROR_COUNT++))
        return 1
    fi
    log_message "OK: Database connection successful"
    return 0
}

check_disk_space() {
    local usage
    usage=$(df /var/log/sync-log-parser | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ "$usage" -gt 90 ]; then
        log_message "ERROR: Disk usage is ${usage}% (>90%)"
        ((ERROR_COUNT++))
        return 1
    fi
    log_message "OK: Disk usage is ${usage}%"
    return 0
}

check_memory() {
    local pid
    local memory_mb
    pid=$(pgrep sync-log-parser)
    if [ -n "$pid" ]; then
        memory_mb=$(ps -o rss= -p "$pid" | awk '{print $1/1024}')
        if (( $(echo "$memory_mb > 512" | bc -l) )); then
            log_message "WARNING: Memory usage is ${memory_mb}MB (>512MB)"
        else
            log_message "OK: Memory usage is ${memory_mb}MB"
        fi
    fi
}

check_log_files() {
    local app_log="/var/log/sync-log-parser/application.log"
    local service_log="/var/log/sync-log-parser/service.log"
    
    if [ ! -f "$app_log" ]; then
        log_message "ERROR: Application log file not found"
        ((ERROR_COUNT++))
    else
        log_message "OK: Application log file exists"
    fi
    
    if [ ! -f "$service_log" ]; then
        log_message "ERROR: Service log file not found"
        ((ERROR_COUNT++))
    else
        log_message "OK: Service log file exists"
    fi
}

# 运行所有检查
log_message "Starting health check..."
check_service
check_process
check_database
check_disk_space
check_memory
check_log_files

if [ $ERROR_COUNT -eq 0 ]; then
    log_message "Health check completed successfully"
    exit 0
else
    log_message "Health check failed with $ERROR_COUNT errors"
    exit 1
fi
```

### 4.2 性能监控

#### 系统资源监控

```bash
# CPU使用率
top -p $(pgrep sync-log-parser)

# 内存使用情况
ps -o pid,ppid,cmd,%mem,%cpu --sort=-%mem -p $(pgrep sync-log-parser)

# 磁盘IO
sudo iotop -p $(pgrep sync-log-parser)

# 网络连接
sudo ss -tulpn | grep sync-log-parser

# 文件描述符使用
sudo lsof -p $(pgrep sync-log-parser) | wc -l
cat /proc/$(pgrep sync-log-parser)/limits | grep "Max open files"
```

#### 应用性能监控

```bash
# 查看处理统计
sync-log-parser --stats

# 查看队列状态
sync-log-parser --queue-status

# 查看数据库连接池状态
sync-log-parser --db-pool-status

# 查看最近处理的文件
tail -20 /var/log/sync-log-parser/application.log | grep "File processed"

# 查看错误统计
grep -c "ERROR" /var/log/sync-log-parser/application.log
```

### 4.3 日志监控

#### 日志分析脚本

```bash
#!/bin/bash
# /usr/local/bin/sync-parser-log-analysis.sh

APP_LOG="/var/log/sync-log-parser/application.log"
SERVICE_LOG="/var/log/sync-log-parser/service.log"
ERROR_LOG="/var/log/sync-log-parser/error.log"

echo "=== Sync Log Parser 日志分析 ==="
echo "分析时间: $(date)"
echo

# 服务状态
echo "1. 服务状态:"
systemctl status sync-log-parser --no-pager
echo

# 最近的错误
echo "2. 最近的错误 (最近1小时):"
if [ -f "$ERROR_LOG" ]; then
    grep "$(date -d '1 hour ago' '+%Y-%m-%d %H')" "$ERROR_LOG" | tail -10
else
    echo "错误日志文件不存在"
fi
echo

# 处理统计
echo "3. 今日处理统计:"
if [ -f "$APP_LOG" ]; then
    today=$(date '+%Y-%m-%d')
    echo "处理的文件数: $(grep "$today" "$APP_LOG" | grep -c "File processed")"
    echo "处理的行数: $(grep "$today" "$APP_LOG" | grep "lines processed" | awk '{sum+=$NF} END {print sum+0}')"
    echo "错误次数: $(grep "$today" "$APP_LOG" | grep -c "ERROR")"
else
    echo "应用日志文件不存在"
fi
echo

# 性能指标
echo "4. 性能指标:"
if pgrep sync-log-parser >/dev/null; then
    pid=$(pgrep sync-log-parser)
    echo "CPU使用率: $(ps -o %cpu= -p $pid)%"
    echo "内存使用: $(ps -o rss= -p $pid | awk '{print $1/1024}')MB"
    echo "运行时间: $(ps -o etime= -p $pid | tr -d ' ')"
else
    echo "进程未运行"
fi
echo

# 磁盘使用
echo "5. 磁盘使用情况:"
df -h /var/log/sync-log-parser /var/lib/sync-log-parser
echo

# 最近的活动
echo "6. 最近的活动 (最近10条):"
if [ -f "$APP_LOG" ]; then
    tail -10 "$APP_LOG"
else
    echo "应用日志文件不存在"
fi
```

### 4.4 告警配置

#### 基于logrotate的告警

```bash
# /etc/logrotate.d/sync-log-parser-alert
/var/log/sync-log-parser/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 sync-parser sync-parser
    postrotate
        # 检查错误日志
        if [ -f /var/log/sync-log-parser/error.log.1 ]; then
            error_count=$(wc -l < /var/log/sync-log-parser/error.log.1)
            if [ $error_count -gt 10 ]; then
                echo "Sync Log Parser: $error_count errors in last 24 hours" | \
                mail -s "Sync Log Parser Alert" admin@example.com
            fi
        fi
        systemctl reload sync-log-parser
    endscript
}
```

#### 基于cron的监控

```bash
# 添加到crontab
sudo crontab -e

# 每5分钟检查服务状态
*/5 * * * * /usr/local/bin/sync-parser-health-check.sh >/dev/null 2>&1 || echo "Sync Log Parser health check failed" | mail -s "Service Alert" admin@example.com

# 每小时生成日志分析报告
0 * * * * /usr/local/bin/sync-parser-log-analysis.sh > /tmp/sync-parser-hourly-report.txt

# 每天清理临时文件
0 2 * * * find /tmp -name "sync-parser-*" -mtime +1 -delete
```

## 5. 故障排除

### 5.1 常见问题诊断

#### 服务无法启动

**问题现象：**
```bash
$ sudo systemctl start sync-log-parser
Job for sync-log-parser.service failed because the control process exited with error code.
```

**诊断步骤：**

1. 查看详细错误信息
```bash
sudo systemctl status sync-log-parser -l
sudo journalctl -u sync-log-parser --since "5 minutes ago"
```

2. 检查配置文件
```bash
sync-log-parser --validate-config
```

3. 检查权限
```bash
ls -la /etc/sync-log-parser/
ls -la /var/log/sync-log-parser/
ls -la /var/lib/sync-log-parser/
```

4. 检查依赖服务
```bash
sudo systemctl status mysql
telnet localhost 3306
```

**常见解决方案：**

- 配置文件语法错误：修正配置文件语法
- 权限问题：重新设置目录和文件权限
- 数据库连接失败：检查数据库服务和连接配置
- 端口占用：检查端口使用情况

#### 数据库连接失败

**问题现象：**
```
ERROR: Database connection failed: (2003, "Can't connect to MySQL server on 'localhost' (111)")
```

**诊断步骤：**

1. 测试数据库连接
```bash
sync-log-parser --test-db
mysql -h localhost -u sync_parser -p obs_logs
```

2. 检查数据库服务
```bash
sudo systemctl status mysql
sudo netstat -tlnp | grep 3306
```

3. 检查配置
```bash
cat /etc/sync-log-parser/database.conf
cat /etc/sync-log-parser/db_password
```

**解决方案：**

- 启动MySQL服务：`sudo systemctl start mysql`
- 检查用户权限：重新创建数据库用户
- 检查防火墙：开放3306端口
- 检查配置：修正数据库连接参数

#### 文件处理缓慢

**问题现象：**
```
WARNING: File processing is slow, current speed: 50 lines/second
```

**诊断步骤：**

1. 检查系统资源
```bash
top -p $(pgrep sync-log-parser)
iotop -p $(pgrep sync-log-parser)
df -h /var/lib/sync-log-parser
```

2. 检查配置参数
```bash
grep -E "(max_workers|batch_size|queue_size)" /etc/sync-log-parser/config.conf
```

3. 检查数据库性能
```bash
mysql -u sync_parser -p -e "SHOW PROCESSLIST;" obs_logs
mysql -u sync_parser -p -e "SHOW ENGINE INNODB STATUS\G" obs_logs
```

**优化方案：**

- 增加工作线程：调整`max_workers`参数
- 优化批量大小：调整`batch_size`参数
- 增加内存限制：调整`memory_limit`参数
- 优化数据库：添加索引，调整配置

#### 内存泄漏

**问题现象：**
```
WARNING: Memory usage is 800MB (>512MB)
```

**诊断步骤：**

1. 监控内存使用
```bash
watch -n 5 "ps -o pid,ppid,cmd,%mem,rss --sort=-%mem -p $(pgrep sync-log-parser)"
```

2. 检查内存配置
```bash
grep memory_limit /etc/sync-log-parser/config.conf
```

3. 分析内存使用
```bash
sudo pmap -d $(pgrep sync-log-parser)
```

**解决方案：**

- 重启服务：`sudo systemctl restart sync-log-parser`
- 调整内存限制：修改配置文件
- 优化批量处理：减少`batch_size`
- 检查代码：查找内存泄漏问题

### 5.2 日志分析

#### 错误日志分析

```bash
# 统计错误类型
grep "ERROR" /var/log/sync-log-parser/application.log | \
    awk '{print $4}' | sort | uniq -c | sort -nr

# 查找数据库错误
grep -i "database\|mysql" /var/log/sync-log-parser/error.log

# 查找文件处理错误
grep -i "file\|processing" /var/log/sync-log-parser/error.log

# 查找内存相关错误
grep -i "memory\|oom" /var/log/sync-log-parser/error.log
```

#### 性能日志分析

```bash
# 统计处理速度
grep "lines processed" /var/log/sync-log-parser/application.log | \
    awk '{print $(NF-1)}' | awk '{sum+=$1; count++} END {print "Average:", sum/count, "lines/second"}'

# 查找慢查询
grep "slow" /var/log/sync-log-parser/application.log

# 统计文件大小分布
grep "File size:" /var/log/sync-log-parser/application.log | \
    awk '{print $NF}' | sort -n | uniq -c
```

### 5.3 故障恢复

#### 服务恢复

```bash
#!/bin/bash
# /usr/local/bin/sync-parser-recovery.sh

set -e

log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $1"
}

log_message "Starting service recovery..."

# 1. 停止服务
log_message "Stopping service..."
sudo systemctl stop sync-log-parser || true

# 2. 检查并清理PID文件
if [ -f /var/run/sync-log-parser.pid ]; then
    log_message "Removing stale PID file..."
    sudo rm -f /var/run/sync-log-parser.pid
fi

# 3. 检查配置
log_message "Validating configuration..."
if ! sync-log-parser --validate-config; then
    log_message "ERROR: Configuration validation failed"
    exit 1
fi

# 4. 测试数据库连接
log_message "Testing database connection..."
if ! sync-log-parser --test-db; then
    log_message "ERROR: Database connection failed"
    exit 1
fi

# 5. 检查磁盘空间
log_message "Checking disk space..."
if [ $(df /var/log/sync-log-parser | awk 'NR==2 {print $5}' | sed 's/%//') -gt 95 ]; then
    log_message "ERROR: Insufficient disk space"
    exit 1
fi

# 6. 清理临时文件
log_message "Cleaning temporary files..."
sudo find /tmp -name "sync-parser-*" -mtime +1 -delete || true

# 7. 重新加载systemd配置
log_message "Reloading systemd configuration..."
sudo systemctl daemon-reload

# 8. 启动服务
log_message "Starting service..."
sudo systemctl start sync-log-parser

# 9. 验证服务状态
sleep 5
if sudo systemctl is-active --quiet sync-log-parser; then
    log_message "Service recovery completed successfully"
else
    log_message "ERROR: Service recovery failed"
    sudo systemctl status sync-log-parser
    exit 1
fi
```

#### 数据恢复

```bash
# 数据库恢复脚本
#!/bin/bash
# /usr/local/bin/sync-parser-db-recovery.sh

BACKUP_DIR="/var/backups/sync-log-parser"
DB_NAME="obs_logs"
DB_USER="sync_parser"
DB_PASSWORD_FILE="/etc/sync-log-parser/db_password"

log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $1"
}

# 检查备份文件
if [ ! -d "$BACKUP_DIR" ]; then
    log_message "ERROR: Backup directory not found: $BACKUP_DIR"
    exit 1
fi

# 查找最新备份
latest_backup=$(ls -t "$BACKUP_DIR"/obs_logs_*.sql 2>/dev/null | head -1)
if [ -z "$latest_backup" ]; then
    log_message "ERROR: No backup files found"
    exit 1
fi

log_message "Found latest backup: $latest_backup"

# 停止服务
log_message "Stopping sync-log-parser service..."
sudo systemctl stop sync-log-parser

# 恢复数据库
log_message "Restoring database from backup..."
mysql -u "$DB_USER" -p"$(cat $DB_PASSWORD_FILE)" "$DB_NAME" < "$latest_backup"

if [ $? -eq 0 ]; then
    log_message "Database restored successfully"
else
    log_message "ERROR: Database restore failed"
    exit 1
fi

# 启动服务
log_message "Starting sync-log-parser service..."
sudo systemctl start sync-log-parser

# 验证恢复
sleep 5
if sync-log-parser --test-db; then
    log_message "Database recovery completed successfully"
else
    log_message "ERROR: Database recovery verification failed"
    exit 1
fi
```

## 6. 备份和恢复

### 6.1 数据备份

#### 自动备份脚本

```bash
#!/bin/bash
# /usr/local/bin/sync-parser-backup.sh

BACKUP_DIR="/var/backups/sync-log-parser"
DB_NAME="obs_logs"
DB_USER="sync_parser"
DB_PASSWORD_FILE="/etc/sync-log-parser/db_password"
RETENTION_DAYS=30

# 创建备份目录
mkdir -p "$BACKUP_DIR"

# 生成备份文件名
backup_date=$(date '+%Y%m%d_%H%M%S')
db_backup_file="$BACKUP_DIR/obs_logs_$backup_date.sql"
config_backup_file="$BACKUP_DIR/config_$backup_date.tar.gz"
log_backup_file="$BACKUP_DIR/logs_$backup_date.tar.gz"

log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $1" | tee -a "$BACKUP_DIR/backup.log"
}

log_message "Starting backup process..."

# 1. 备份数据库
log_message "Backing up database..."
mysqldump -u "$DB_USER" -p"$(cat $DB_PASSWORD_FILE)" \
    --single-transaction --routines --triggers \
    "$DB_NAME" > "$db_backup_file"

if [ $? -eq 0 ]; then
    log_message "Database backup completed: $db_backup_file"
    gzip "$db_backup_file"
else
    log_message "ERROR: Database backup failed"
    exit 1
fi

# 2. 备份配置文件
log_message "Backing up configuration files..."
tar -czf "$config_backup_file" -C /etc sync-log-parser/

if [ $? -eq 0 ]; then
    log_message "Configuration backup completed: $config_backup_file"
else
    log_message "ERROR: Configuration backup failed"
fi

# 3. 备份日志文件（可选）
log_message "Backing up log files..."
tar -czf "$log_backup_file" -C /var/log sync-log-parser/

if [ $? -eq 0 ]; then
    log_message "Log backup completed: $log_backup_file"
else
    log_message "WARNING: Log backup failed"
fi

# 4. 清理旧备份
log_message "Cleaning old backups (older than $RETENTION_DAYS days)..."
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +$RETENTION_DAYS -delete

# 5. 验证备份
log_message "Verifying backup integrity..."
if [ -f "$db_backup_file.gz" ]; then
    if gzip -t "$db_backup_file.gz"; then
        log_message "Database backup verification passed"
    else
        log_message "ERROR: Database backup verification failed"
    fi
fi

log_message "Backup process completed"

# 显示备份统计
log_message "Backup statistics:"
log_message "Database backup size: $(du -h $db_backup_file.gz | cut -f1)"
log_message "Config backup size: $(du -h $config_backup_file | cut -f1)"
log_message "Log backup size: $(du -h $log_backup_file | cut -f1)"
log_message "Total backups in directory: $(ls -1 $BACKUP_DIR/*.gz | wc -l)"
```

#### 备份计划任务

```bash
# 添加到crontab
sudo crontab -e

# 每天凌晨2点进行完整备份
0 2 * * * /usr/local/bin/sync-parser-backup.sh

# 每6小时进行数据库增量备份
0 */6 * * * /usr/local/bin/sync-parser-incremental-backup.sh

# 每周日进行完整系统备份
0 1 * * 0 /usr/local/bin/sync-parser-full-backup.sh
```

### 6.2 远程备份

#### rsync备份脚本

```bash
#!/bin/bash
# /usr/local/bin/sync-parser-remote-backup.sh

LOCAL_BACKUP_DIR="/var/backups/sync-log-parser"
REMOTE_HOST="backup.example.com"
REMOTE_USER="backup"
REMOTE_DIR="/backups/sync-log-parser"
SSH_KEY="/root/.ssh/backup_key"

log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $1"
}

# 检查本地备份目录
if [ ! -d "$LOCAL_BACKUP_DIR" ]; then
    log_message "ERROR: Local backup directory not found: $LOCAL_BACKUP_DIR"
    exit 1
fi

# 同步到远程服务器
log_message "Starting remote backup sync..."
rsync -avz --delete \
    -e "ssh -i $SSH_KEY" \
    "$LOCAL_BACKUP_DIR/" \
    "$REMOTE_USER@$REMOTE_HOST:$REMOTE_DIR/"

if [ $? -eq 0 ]; then
    log_message "Remote backup sync completed successfully"
else
    log_message "ERROR: Remote backup sync failed"
    exit 1
fi

# 验证远程备份
log_message "Verifying remote backup..."
remote_count=$(ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" "ls -1 $REMOTE_DIR/*.gz 2>/dev/null | wc -l")
local_count=$(ls -1 "$LOCAL_BACKUP_DIR"/*.gz 2>/dev/null | wc -l)

if [ "$remote_count" -eq "$local_count" ]; then
    log_message "Remote backup verification passed ($remote_count files)"
else
    log_message "WARNING: Remote backup verification failed (local: $local_count, remote: $remote_count)"
fi
```

### 6.3 恢复流程

#### 完整恢复流程

```bash
#!/bin/bash
# /usr/local/bin/sync-parser-restore.sh

BACKUP_DIR="/var/backups/sync-log-parser"
DB_NAME="obs_logs"
DB_USER="sync_parser"
DB_PASSWORD_FILE="/etc/sync-log-parser/db_password"

usage() {
    echo "Usage: $0 [OPTIONS]"
    echo "Options:"
    echo "  -d DATE     Restore from specific date (YYYYMMDD)"
    echo "  -f FILE     Restore from specific backup file"
    echo "  -c          Restore configuration only"
    echo "  -l          List available backups"
    echo "  -h          Show this help"
}

list_backups() {
    echo "Available backups:"
    echo "Database backups:"
    ls -la "$BACKUP_DIR"/obs_logs_*.sql.gz 2>/dev/null | awk '{print $9, $5, $6, $7, $8}'
    echo
    echo "Configuration backups:"
    ls -la "$BACKUP_DIR"/config_*.tar.gz 2>/dev/null | awk '{print $9, $5, $6, $7, $8}'
}

restore_database() {
    local backup_file="$1"
    
    if [ ! -f "$backup_file" ]; then
        echo "ERROR: Backup file not found: $backup_file"
        return 1
    fi
    
    echo "Restoring database from: $backup_file"
    
    # 停止服务
    echo "Stopping sync-log-parser service..."
    sudo systemctl stop sync-log-parser
    
    # 创建数据库备份
    echo "Creating current database backup..."
    mysqldump -u "$DB_USER" -p"$(cat $DB_PASSWORD_FILE)" "$DB_NAME" > "/tmp/obs_logs_pre_restore_$(date +%Y%m%d_%H%M%S).sql"
    
    # 恢复数据库
    echo "Restoring database..."
    if [[ "$backup_file" == *.gz ]]; then
        zcat "$backup_file" | mysql -u "$DB_USER" -p"$(cat $DB_PASSWORD_FILE)" "$DB_NAME"
    else
        mysql -u "$DB_USER" -p"$(cat $DB_PASSWORD_FILE)" "$DB_NAME" < "$backup_file"
    fi
    
    if [ $? -eq 0 ]; then
        echo "Database restore completed successfully"
    else
        echo "ERROR: Database restore failed"
        return 1
    fi
    
    # 启动服务
    echo "Starting sync-log-parser service..."
    sudo systemctl start sync-log-parser
    
    # 验证恢复
    sleep 5
    if sync-log-parser --test-db; then
        echo "Database restore verification passed"
    else
        echo "ERROR: Database restore verification failed"
        return 1
    fi
}

restore_config() {
    local backup_file="$1"
    
    if [ ! -f "$backup_file" ]; then
        echo "ERROR: Configuration backup file not found: $backup_file"
        return 1
    fi
    
    echo "Restoring configuration from: $backup_file"
    
    # 备份当前配置
    echo "Backing up current configuration..."
    sudo tar -czf "/tmp/config_pre_restore_$(date +%Y%m%d_%H%M%S).tar.gz" -C /etc sync-log-parser/
    
    # 恢复配置
    echo "Restoring configuration files..."
    sudo tar -xzf "$backup_file" -C /etc/
    
    if [ $? -eq 0 ]; then
        echo "Configuration restore completed successfully"
        
        # 验证配置
        if sync-log-parser --validate-config; then
            echo "Configuration validation passed"
        else
            echo "ERROR: Configuration validation failed"
            return 1
        fi
        
        # 重载配置
        echo "Reloading service configuration..."
        sudo systemctl reload sync-log-parser
    else
        echo "ERROR: Configuration restore failed"
        return 1
    fi
}

# 解析命令行参数
while getopts "d:f:clh" opt; do
    case $opt in
        d)
            DATE="$OPTARG"
            DB_BACKUP_FILE="$BACKUP_DIR/obs_logs_${DATE}_*.sql.gz"
            CONFIG_BACKUP_FILE="$BACKUP_DIR/config_${DATE}_*.tar.gz"
            ;;
        f)
            BACKUP_FILE="$OPTARG"
            ;;
        c)
            CONFIG_ONLY=true
            ;;
        l)
            list_backups
            exit 0
            ;;
        h)
            usage
            exit 0
            ;;
        \?)
            echo "Invalid option: -$OPTARG" >&2
            usage
            exit 1
            ;;
    esac
done

# 执行恢复
if [ -n "$BACKUP_FILE" ]; then
    if [[ "$BACKUP_FILE" == *.sql* ]]; then
        restore_database "$BACKUP_FILE"
    elif [[ "$BACKUP_FILE" == *config* ]]; then
        restore_config "$BACKUP_FILE"
    else
        echo "ERROR: Unknown backup file type"
        exit 1
    fi
elif [ -n "$DATE" ]; then
    if [ "$CONFIG_ONLY" = true ]; then
        config_file=$(ls "$BACKUP_DIR"/config_${DATE}_*.tar.gz 2>/dev/null | head -1)
        if [ -n "$config_file" ]; then
            restore_config "$config_file"
        else
            echo "ERROR: No configuration backup found for date $DATE"
            exit 1
        fi
    else
        db_file=$(ls "$BACKUP_DIR"/obs_logs_${DATE}_*.sql.gz 2>/dev/null | head -1)
        config_file=$(ls "$BACKUP_DIR"/config_${DATE}_*.tar.gz 2>/dev/null | head -1)
        
        if [ -n "$db_file" ]; then
            restore_database "$db_file"
        else
            echo "ERROR: No database backup found for date $DATE"
            exit 1
        fi
        
        if [ -n "$config_file" ]; then
            restore_config "$config_file"
        else
            echo "WARNING: No configuration backup found for date $DATE"
        fi
    fi
else
    echo "ERROR: No backup specified"
    usage
    exit 1
fi

echo "Restore process completed"
```

## 7. 性能优化

### 7.1 系统级优化

#### 内核参数优化

```bash
# /etc/sysctl.d/99-sync-log-parser.conf

# 文件系统优化
fs.file-max = 65536
fs.inotify.max_user_watches = 524288
fs.inotify.max_user_instances = 256

# 网络优化
net.core.somaxconn = 1024
net.core.netdev_max_backlog = 5000
net.ipv4.tcp_max_syn_backlog = 1024

# 内存管理
vm.swappiness = 10
vm.dirty_ratio = 15
vm.dirty_background_ratio = 5

# 应用生效
# sudo sysctl -p /etc/sysctl.d/99-sync-log-parser.conf
```

#### 文件系统优化

```bash
# 挂载选项优化
# /etc/fstab
/dev/sdb1 /var/lib/sync-log-parser ext4 defaults,noatime,nodiratime 0 2
/dev/sdc1 /var/log/sync-log-parser ext4 defaults,noatime,nodiratime 0 2

# 创建专用分区（推荐）
sudo mkfs.ext4 -L sync-parser-data /dev/sdb1
sudo mkfs.ext4 -L sync-parser-logs /dev/sdc1

# 设置合适的权限
sudo chown sync-parser:sync-parser /var/lib/sync-log-parser
sudo chown sync-parser:sync-parser /var/log/sync-log-parser
```

### 7.2 应用级优化

#### 配置参数调优

```ini
# /etc/sync-log-parser/config.conf - 高性能配置

[performance]
# 根据CPU核心数设置工作线程
max_workers = 8
# 增大队列大小
queue_size = 5000
# 增大内存限制
memory_limit = 1024MB
# 优化批量处理大小
batch_size = 500
# 减少处理超时
processing_timeout = 180
# 增大读取缓冲区
read_buffer_size = 65536
# 启用性能监控
enable_performance_monitoring = true

[monitoring]
# 减少检查间隔
check_interval = 0.5
# 增大文件稳定时间
file_stable_time = 3
# 启用重复检测
enable_duplicate_detection = true
duplicate_detection_method = checksum
```

#### 数据库优化

```sql
-- MySQL配置优化
-- /etc/mysql/mysql.conf.d/sync-parser.cnf

[mysqld]
# 连接设置
max_connections = 200
max_connect_errors = 100000

# 缓冲区设置
innodb_buffer_pool_size = 1G
innodb_log_file_size = 256M
innodb_log_buffer_size = 16M
innodb_flush_log_at_trx_commit = 2

# 查询缓存
query_cache_size = 128M
query_cache_type = 1
query_cache_limit = 2M

# 临时表设置
tmp_table_size = 128M
max_heap_table_size = 128M

# 线程设置
thread_cache_size = 16
thread_stack = 256K

# 其他优化
skip_name_resolve = 1
innodb_flush_method = O_DIRECT
innodb_file_per_table = 1
```

### 7.3 监控和调优

#### 性能监控脚本

```bash
#!/bin/bash
# /usr/local/bin/sync-parser-performance-monitor.sh

MONITOR_LOG="/var/log/sync-log-parser/performance.log"
PID=$(pgrep sync-log-parser)

if [ -z "$PID" ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') ERROR: sync-log-parser process not found" >> "$MONITOR_LOG"
    exit 1
fi

# 收集性能指标
CPU_USAGE=$(ps -o %cpu= -p $PID | tr -d ' ')
MEMORY_MB=$(ps -o rss= -p $PID | awk '{print $1/1024}')
FD_COUNT=$(lsof -p $PID 2>/dev/null | wc -l)
THREAD_COUNT=$(ps -o nlwp= -p $PID | tr -d ' ')

# 系统指标
LOAD_AVG=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | sed 's/,//')
DISK_USAGE=$(df /var/lib/sync-log-parser | awk 'NR==2 {print $5}' | sed 's/%//')
MEMORY_TOTAL=$(free -m | awk 'NR==2{print $2}')
MEMORY_USED=$(free -m | awk 'NR==2{print $3}')
MEMOR