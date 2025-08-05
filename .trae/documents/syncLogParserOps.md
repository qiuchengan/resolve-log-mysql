# Sync日志解析系统运维手册 v1.0

## 1. 生产环境部署

### 1.1 服务器要求

**硬件配置：**
- CPU：2核心以上
- 内存：4GB以上（推荐8GB）
- 磁盘：50GB以上可用空间
- 网络：稳定的内网连接

**软件环境：**
- 操作系统：CentOS 7+, Ubuntu 18.04+, RHEL 7+
- Python：3.8+ （推荐3.9+）
- MySQL：5.7+ 或 MariaDB 10.3+
- 系统用户：具有sudo权限的非root用户

### 1.2 系统用户创建

```bash
# 创建专用系统用户
sudo useradd -m -s /bin/bash syncparser
sudo usermod -aG wheel syncparser  # CentOS
# 或
sudo usermod -aG sudo syncparser   # Ubuntu

# 切换到系统用户
sudo su - syncparser
```

### 1.3 Python环境部署

```bash
# 安装Python 3.8+（如果系统版本较低）
# CentOS/RHEL
sudo yum install python38 python38-pip python38-venv

# Ubuntu/Debian
sudo apt update
sudo apt install python3.8 python3.8-pip python3.8-venv

# 创建应用目录
sudo mkdir -p /opt/sync_log_parser
sudo chown syncparser:syncparser /opt/sync_log_parser
cd /opt/sync_log_parser

# 创建虚拟环境
python3.8 -m venv venv
source venv/bin/activate

# 升级pip
pip install --upgrade pip
```

### 1.4 应用部署

```bash
# 部署应用代码
cp -r /path/to/sync_log_parser/* /opt/sync_log_parser/

# 安装依赖
pip install -r requirements.txt

# 创建必要目录
mkdir -p logfiles logfiles.bak logs

# 设置目录权限
chmod 755 logfiles logfiles.bak
chmod 644 config.ini
chmod +x main.py
```

### 1.5 数据库配置

**MySQL安装和配置：**
```bash
# CentOS/RHEL 安装MySQL
sudo yum install mysql-server
sudo systemctl start mysqld
sudo systemctl enable mysqld

# Ubuntu/Debian 安装MySQL
sudo apt install mysql-server
sudo systemctl start mysql
sudo systemctl enable mysql

# 安全配置
sudo mysql_secure_installation
```

**数据库初始化：**
```sql
-- 登录MySQL
mysql -u root -p

-- 创建数据库用户
CREATE USER 'import_log'@'localhost' IDENTIFIED BY 'your_secure_password';
GRANT ALL PRIVILEGES ON obs_logs.* TO 'import_log'@'localhost';
FLUSH PRIVILEGES;

-- 退出并执行初始化脚本
exit
mysql -u root -p < init_database.sql
```

### 1.6 配置文件设置

```bash
# 编辑生产配置
vim config.ini
```

```ini
[database]
host = localhost
port = 3306
user = import_log
password = your_secure_password
database = obs_logs
charset = utf8mb4

[directories]
watch_dir = /opt/sync_log_parser/logfiles
backup_dir = /opt/sync_log_parser/logfiles.bak

[logging]
level = INFO
file = /opt/sync_log_parser/logs/sync_parser.log
max_size = 10485760
backup_count = 5
```

## 2. 系统服务配置

### 2.1 Systemd服务配置

创建服务文件：
```bash
sudo vim /etc/systemd/system/sync-log-parser.service
```

```ini
[Unit]
Description=Sync Log Parser Service
After=network.target mysql.service
Requires=mysql.service

[Service]
Type=simple
User=syncparser
Group=syncparser
WorkingDirectory=/opt/sync_log_parser
Environment=PATH=/opt/sync_log_parser/venv/bin
ExecStart=/opt/sync_log_parser/venv/bin/python main.py
ExecReload=/bin/kill -HUP $MAINPID
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=sync-log-parser

# 安全设置
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/opt/sync_log_parser

[Install]
WantedBy=multi-user.target
```

### 2.2 服务管理

```bash
# 重载systemd配置
sudo systemctl daemon-reload

# 启用服务
sudo systemctl enable sync-log-parser.service

# 启动服务
sudo systemctl start sync-log-parser.service

# 查看服务状态
sudo systemctl status sync-log-parser.service

# 查看服务日志
sudo journalctl -u sync-log-parser.service -f

# 停止服务
sudo systemctl stop sync-log-parser.service

# 重启服务
sudo systemctl restart sync-log-parser.service
```

## 3. 监控配置

### 3.1 日志监控

**应用日志位置：**
- 应用日志：`/opt/sync_log_parser/logs/sync_parser.log`
- 系统日志：`journalctl -u sync-log-parser.service`

**日志轮转配置：**
```bash
sudo vim /etc/logrotate.d/sync-log-parser
```

```
/opt/sync_log_parser/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 syncparser syncparser
    postrotate
        systemctl reload sync-log-parser.service > /dev/null 2>&1 || true
    endscript
}
```

### 3.2 性能监控

**系统资源监控脚本：**
```bash
#!/bin/bash
# /opt/sync_log_parser/scripts/monitor.sh

SERVICE_NAME="sync-log-parser"
LOG_FILE="/opt/sync_log_parser/logs/monitor.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# 检查服务状态
if systemctl is-active --quiet $SERVICE_NAME; then
    STATUS="RUNNING"
else
    STATUS="STOPPED"
    echo "$TIMESTAMP [ERROR] Service $SERVICE_NAME is not running" >> $LOG_FILE
fi

# 检查进程资源使用
PID=$(systemctl show --property MainPID --value $SERVICE_NAME)
if [ "$PID" != "0" ]; then
    CPU_USAGE=$(ps -p $PID -o %cpu --no-headers)
    MEM_USAGE=$(ps -p $PID -o %mem --no-headers)
    echo "$TIMESTAMP [INFO] Service: $STATUS, CPU: $CPU_USAGE%, Memory: $MEM_USAGE%" >> $LOG_FILE
fi

# 检查数据库连接
cd /opt/sync_log_parser
source venv/bin/activate
python check_db.py >> $LOG_FILE 2>&1
```

**添加到crontab：**
```bash
# 编辑crontab