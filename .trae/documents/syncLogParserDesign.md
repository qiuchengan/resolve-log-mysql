# Sync日志解析系统设计文档 v1.0

## 1. 产品概述

Sync日志解析系统是一个基于Python的后台服务程序，用于实时监控和解析文件同步日志，并将解析结果存储到MySQL数据库中。系统采用文件监控机制，当检测到包含"sync"关键字的日志文件时，自动进行解析、入库和文件归档操作。

**核心价值：**
- 解决文件同步日志的自动化处理问题，提高运维效率
- 为系统管理员和开发人员提供结构化的日志数据查询能力
- 通过实时监控确保日志数据的及时处理和完整性
- 支持成功和失败日志的差异化解析，提供详细的统计信息

**技术特点：**
- 基于事件驱动的文件监控机制
- 支持MySQL数据库连接池和重试机制
- 智能重复文件检测，避免数据重复导入
- 完整的错误处理和日志记录体系

## 2. 核心功能

### 2.1 用户角色

本系统为后台服务程序，无需用户角色区分，主要服务于系统管理员和运维人员。

### 2.2 功能模块

系统包含以下核心功能模块：

1. **文件监控模块**：实时监控logfiles目录，检测包含"sync"的新文件
2. **日志解析模块**：解析sync日志文件内容，提取结构化数据
3. **数据库操作模块**：将解析结果写入MySQL数据库
4. **文件管理模块**：处理完成后将文件移动到备份目录
5. **重复检测模块**：避免重复处理同名文件
6. **控制台输出模块**：显示处理进度和状态信息

### 2.3 系统架构

```mermaid
graph TB
    A[文件监控服务] --> B[事件处理器]
    B --> C{文件类型检查}
    C -->|sync文件| D[重复检测]
    C -->|非sync文件| E[忽略]
    D -->|新文件| F[日志解析器]
    D -->|已存在| G[跳过处理]
    F --> H[数据提取]
    H --> I[数据库写入]
    I --> J[文件归档]
    J --> K[状态输出]
    
    subgraph "核心组件"
        L[DatabaseManager]
        M[LogParser]
        N[FileManager]
        O[ConsoleOutput]
    end
    
    I -.-> L
    F -.-> M
    J -.-> N
    K -.-> O
```

### 2.4 模块详情

| 模块名称 | 功能描述 | 核心特性 | 技术实现 |
|----------|----------|----------|----------|
| 文件监控模块 | 使用watchdog库实时监控文件变化 | 自动检测、实时响应、过滤sync文件 | Observer模式、事件驱动 |
| 日志解析模块 | 解析成功和失败日志的不同格式 | 正则表达式匹配、数据提取、格式标准化 | 多模式匹配、异常处理 |
| 数据库操作模块 | 连接MySQL并执行插入操作 | 事务处理、错误重试、连接池管理 | PyMySQL、连接池、重试机制 |
| 文件管理模块 | 移动处理完成的文件到备份目录 | 原子操作、路径验证、权限检查 | shutil、pathlib、异常处理 |
| 重复检测模块 | 检查文件是否已被处理过 | 文件名查询、状态记录 | 数据库查询、唯一约束 |
| 控制台输出模块 | 实时显示处理状态和进度 | 时间戳记录、彩色输出、日志级别 | colorama、logging模块 |

## 3. 核心流程

### 主要操作流程

1. **系统启动**：初始化数据库连接，启动文件监控服务
2. **文件检测**：监控logfiles目录，检测包含"sync"的新文件
3. **重复验证**：检查文件是否已在数据库中存在记录
4. **日志解析**：根据文件类型（成功/失败）解析日志内容
5. **数据入库**：将文件信息写入files表，日志内容写入contents表
6. **文件归档**：将处理完成的文件移动到logfiles.bak目录
7. **状态输出**：在控制台显示处理结果

### 系统流程图

```mermaid
graph TD
    A[系统启动] --> B[初始化数据库连接]
    B --> C[启动文件监控服务]
    C --> D[检测到sync文件]
    D --> E{文件是否已处理?}
    E -->|是| F[输出已导入信息]
    E -->|否| G[解析日志文件]
    G --> H[提取结构化数据]
    H --> I[写入files表]
    I --> J[写入contents表]
    J --> K[移动文件到备份目录]
    K --> L[输出导入成功信息]
    F --> M[继续监控]
    L --> M[继续监控]
    M --> D
```

## 4. 数据库设计

### 4.1 数据模型

```mermaid
erDiagram
    FILES ||--o{ CONTENTS : contains
    
    FILES {
        int id PK
        varchar filename UK
        bigint file_size
        int line_count
        enum file_type
        datetime import_time
        datetime created_at
    }
    
    CONTENTS {
        int id PK
        int file_id FK
        varchar source_filename
        datetime log_timestamp
        varchar file_size_str
        varchar md5_value
        text source_path
        text destination_path
        int cost_ms
        int status_code
        enum message_type
        text message_content
        varchar request_id
        datetime created_at
    }
```

### 4.2 表结构设计

**FILES表（文件记录表）**
- **主键**：id（自增主键）
- **唯一键**：filename（文件名唯一约束）
- **索引**：filename, import_time, file_type
- **用途**：记录已处理的日志文件基本信息

**CONTENTS表（日志内容记录表）**
- **主键**：id（自增主键）
- **外键**：file_id（关联FILES表）
- **索引**：file_id, log_timestamp, status_code, message_type
- **用途**：存储解析后的日志详细内容

### 4.3 数据字典

| 字段名 | 数据类型 | 长度 | 允许空 | 默认值 | 说明 |
|--------|----------|------|--------|--------|----- |
| **FILES表** |
| id | INT | - | NO | AUTO_INCREMENT | 主键ID |
| filename | VARCHAR | 255 | NO | - | 文件名（唯一） |
| file_size | BIGINT | - | YES | 0 | 文件大小（字节） |
| line_count | INT | - | YES | 0 | 文件行数 |
| file_type | ENUM | - | YES | 'unknown' | 文件类型：success/failed/unknown |
| import_time | DATETIME | - | YES | CURRENT_TIMESTAMP | 导入时间 |
| created_at | DATETIME | - | YES | CURRENT_TIMESTAMP | 创建时间 |
| **CONTENTS表** |
| id | INT | - | NO | AUTO_INCREMENT | 主键ID |
| file_id | INT | - | NO | - | 关联文件ID |
| source_filename | VARCHAR | 255 | NO | - | 源日志文件名 |
| log_timestamp | DATETIME | - | YES | - | 日志时间戳 |
| file_size_str | VARCHAR | 50 | YES | - | 文件大小字符串 |
| md5_value | VARCHAR | 32 | YES | - | MD5值 |
| source_path | TEXT | - | YES | - | 源路径 |
| destination_path | TEXT | - | YES | - | 目标路径 |
| cost_ms | INT | - | YES | - | 耗时（毫秒） |
| status_code | INT | - | YES | - | 状态码 |
| message_type | ENUM | - | YES | - | 消息类型：success/error/info |
| message_content | TEXT | - | YES | - | 消息内容 |
| request_id | VARCHAR | 100 | YES | - | 请求ID |
| created_at | DATETIME | - | YES | CURRENT_TIMESTAMP | 创建时间 |

## 5. 用户界面设计

### 5.1 设计风格

作为后台服务程序，主要通过控制台界面与用户交互：

- **输出格式**：结构化的时间戳 + 状态信息
- **颜色方案**：成功信息（绿色）、警告信息（黄色）、错误信息（红色）
- **字体要求**：等宽字体，确保对齐效果
- **信息层级**：时间戳、操作类型、文件名、处理结果

### 5.2 控制台界面设计

| 输出类型 | 格式示例 | 颜色标识 |
|----------|----------|----------|
| 系统启动 | `2024-01-15 10:30:00 [INFO] Sync日志解析系统启动成功` | 蓝色 |
| 开始导入 | `2024-01-15 10:30:15 [PROCESS] 正在导入 sync_succeed_report_xxx.txt` | 白色 |
| 导入成功 | `2024-01-15 10:30:16 [SUCCESS] sync_succeed_report_xxx.txt 导入完成` | 绿色 |
| 重复文件 | `2024-01-15 10:30:20 [SKIP] sync_failed_report_xxx.txt 已导入过` | 黄色 |
| 错误信息 | `2024-01-15 10:30:25 [ERROR] 数据库连接失败` | 红色 |

### 5.3 响应性

系统为命令行程序，主要考虑：
- **跨平台兼容**：支持Windows、Linux、macOS
- **终端适配**：自动适应不同终端窗口大小
- **编码支持**：UTF-8编码，支持中文文件名和路径
