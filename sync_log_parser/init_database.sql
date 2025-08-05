-- Sync日志解析系统数据库初始化脚本
-- 创建数据库和表结构

-- 创建数据库
CREATE DATABASE IF NOT EXISTS obs_logs CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE obs_logs;

-- 创建files表（文件记录表）
CREATE TABLE IF NOT EXISTS files (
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

-- 创建contents表（日志内容记录表）
CREATE TABLE IF NOT EXISTS contents (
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

-- 显示创建结果
SELECT 'Database and tables created successfully!' as Result;

-- 显示表结构
SHOW TABLES;
DESCRIBE files;
DESCRIBE contents;