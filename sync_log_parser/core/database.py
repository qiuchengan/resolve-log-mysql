#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库操作模块

负责数据库连接、初始化和数据操作。
"""

import pymysql
import logging
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from config.settings import Settings
from utils.logger import LoggerMixin
from utils.console import ConsoleOutput
from core.db_pool import DatabaseConnectionPool


class DatabaseManager:
    """数据库管理类"""
    
    def __init__(self, db_config: Dict[str, Any], console: Optional[ConsoleOutput] = None):
        """初始化数据库管理器
        
        Args:
            db_config: 数据库配置字典
            console: 控制台输出器
        """
        self.db_config = db_config
        self.connection = None
        self.logger = logging.getLogger(__name__)
        self.console = console or ConsoleOutput()
        self.connection_pool = None
        self._pool_initialized = False
    
    def _initialize_connection_pool(self):
        """初始化连接池"""
        if not self._pool_initialized:
            try:
                self.connection_pool = DatabaseConnectionPool(
                    db_config=self.db_config,
                    min_connections=2,
                    max_connections=10,
                    max_idle_time=3600,
                    health_check_interval=300
                )
                self._pool_initialized = True
                self.logger.info("数据库连接池初始化成功")
            except Exception as e:
                self.console.error(f"数据库连接池初始化失败: {e}")
                self.logger.error(f"数据库连接池初始化失败: {e}")
                raise
    
    def connect(self, max_retries=3, retry_delay=1):
        """连接数据库，带重试机制"""
        if not self._pool_initialized:
            self._initialize_connection_pool()
        
        # 测试连接池是否工作正常
        for attempt in range(max_retries):
            try:
                with self.connection_pool.get_connection(timeout=10) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute("SELECT 1")
                        cursor.fetchone()
                self.logger.info(f"数据库连接池测试成功")
                return
            except Exception as e:
                error_msg = f"数据库连接测试失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}"
                self.console.error(error_msg)
                self.logger.warning(error_msg)
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2  # 指数退避
                else:
                    final_error = f"数据库连接失败，已尝试 {max_retries} 次"
                    self.console.error(final_error)
                    self.logger.error(final_error)
                    raise
    
    def disconnect(self):
        """断开数据库连接"""
        if self.connection_pool:
            self.connection_pool.close_all()
            self.connection_pool = None
            self._pool_initialized = False
            self.logger.info("数据库连接池已关闭")
        
        if self.connection:
            self.connection.close()
            self.connection = None
            self.logger.info("数据库连接已断开")
    
    def init_database(self):
        """初始化数据库和表结构"""
        # 先连接到MySQL服务器（不指定数据库）
        temp_config = self.db_config.copy()
        temp_config.pop('database', None)
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                temp_connection = pymysql.connect(**temp_config, autocommit=True)
                
                try:
                    with temp_connection.cursor() as cursor:
                        # 创建数据库
                        cursor.execute(
                            f"CREATE DATABASE IF NOT EXISTS {self.db_config['database']} "
                            f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                        )
                        self.logger.info(f"数据库 {self.db_config['database']} 创建成功")
                finally:
                    temp_connection.close()
                break
                
            except Exception as e:
                error_msg = f"创建数据库失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}"
                self.console.error(error_msg)
                self.logger.error(error_msg)
                if attempt < max_retries - 1:
                    time.sleep(2)
                else:
                    raise
        
        # 连接到指定数据库
        self.connect()
        
        # 创建表结构
        self._create_tables()
    
    def _create_tables(self):
        """创建表结构"""
        # 创建files表
        files_sql = """
        CREATE TABLE IF NOT EXISTS files (
            id INT AUTO_INCREMENT PRIMARY KEY,
            filename VARCHAR(255) NOT NULL UNIQUE COMMENT '文件名',
            file_size BIGINT DEFAULT 0 COMMENT '文件大小(字节)',
            line_count INT DEFAULT 0 COMMENT '实际日志条目数',
            file_type ENUM('success', 'failed', 'unknown') DEFAULT 'unknown' COMMENT '文件类型',
            start_at DATETIME COMMENT '日志开始时间',
            end_at DATETIME COMMENT '日志结束时间',
            succeed_count INT DEFAULT 0 COMMENT '成功数量',
            succeed_bytes BIGINT DEFAULT 0 COMMENT '成功字节数',
            failed_count INT DEFAULT 0 COMMENT '失败数量',
            cost VARCHAR(50) COMMENT '总耗时',
            import_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '导入时间',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
            INDEX idx_filename (filename),
            INDEX idx_import_time (import_time),
            INDEX idx_file_type (file_type),
            INDEX idx_start_at (start_at),
            INDEX idx_succeed_bytes (succeed_bytes)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='日志文件记录表'
        """
        
        # 创建contents表
        contents_sql = """
        CREATE TABLE IF NOT EXISTS contents (
            id INT AUTO_INCREMENT PRIMARY KEY,
            file_id INT NOT NULL COMMENT '关联的文件ID',
            log_file VARCHAR(500) NOT NULL COMMENT '日志文件名',
            log_timestamp DATETIME COMMENT '日志时间戳',
            file_size VARCHAR(50) COMMENT '文件大小字符串',
            md5_hash VARCHAR(32) COMMENT 'MD5值',
            src TEXT COMMENT '源路径',
            dst TEXT COMMENT '目标路径',
            cost VARCHAR(50) COMMENT '耗时',
            status_code VARCHAR(10) COMMENT '状态码',
            success_message TEXT COMMENT '成功消息',
            error_code VARCHAR(50) COMMENT '错误代码',
            error_message TEXT COMMENT '错误消息',
            request_id VARCHAR(100) COMMENT '请求ID',
            log_type ENUM('success', 'failed') NOT NULL COMMENT '日志类型',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
            FOREIGN KEY (file_id) REFERENCES files(id) ON DELETE CASCADE,
            INDEX idx_file_id (file_id),
            INDEX idx_log_file (log_file),
            INDEX idx_status_code (status_code),
            INDEX idx_log_type (log_type)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='日志内容记录表'
        """
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with self.connection_pool.get_connection(timeout=30) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(files_sql)
                        cursor.execute(contents_sql)
                        self.logger.info("数据库表结构创建成功")
                return
            except Exception as e:
                error_msg = f"创建表结构失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}"
                self.console.error(error_msg)
                self.logger.error(error_msg)
                if attempt < max_retries - 1:
                    time.sleep(2)
                else:
                    raise
    
    def is_file_processed(self, filename: str) -> Tuple[bool, bool]:
        """检查文件是否已被处理
        
        Args:
            filename: 文件名
            
        Returns:
            Tuple[bool, bool]: (是否已处理, 检查是否成功)
        """
        if not self._pool_initialized:
            try:
                self._initialize_connection_pool()
            except Exception as e:
                error_msg = f"初始化连接池失败: {str(e)}"
                self.console.error(error_msg)
                self.logger.error(error_msg)
                return False, False
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with self.connection_pool.get_connection(timeout=10) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(
                            "SELECT COUNT(*) FROM files WHERE filename = %s",
                            (filename,)
                        )
                        count = cursor.fetchone()[0]
                        return count > 0, True
            except Exception as e:
                error_msg = f"检查文件处理状态失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}"
                self.console.error(error_msg)
                self.logger.error(error_msg)
                if attempt < max_retries - 1:
                    time.sleep(1)
                else:
                    return False, False
    
    def insert_file_record(self, filename: str, file_path: str = None, file_size: int = 0, 
                          file_type: str = 'unknown', line_count: int = 0, 
                          start_at: datetime = None, end_at: datetime = None,
                          succeed_count: int = 0, succeed_bytes: int = 0, 
                          failed_count: int = 0, cost: str = None) -> Optional[int]:
        """
        插入文件记录
        
        Args:
            filename: 文件名
            file_path: 文件路径（可选）
            file_size: 文件大小
            file_type: 文件类型
            line_count: 实际日志条目数
            start_at: 日志开始时间
            end_at: 日志结束时间
            succeed_count: 成功数量
            succeed_bytes: 成功字节数
            failed_count: 失败数量
            cost: 总耗时
            
        Returns:
            插入记录的ID，如果记录已存在则返回已存在记录的ID，失败返回None
        """
        # 处理时区信息，确保存储到数据库的时间是正确的本地时间
        def _normalize_datetime(dt):
            """将带时区的datetime转换为naive datetime，保持显示的时间值不变"""
            if dt is None:
                return None
            if dt.tzinfo is not None:
                # 移除时区信息，保持时间值不变
                # 这样存储到数据库的就是我们想要显示的时间
                return dt.replace(tzinfo=None)
            return dt
        
        # 规范化时间参数
        start_at = _normalize_datetime(start_at)
        end_at = _normalize_datetime(end_at)
        if not self._pool_initialized:
            try:
                self._initialize_connection_pool()
            except Exception as e:
                error_msg = f"初始化连接池失败: {str(e)}"
                self.console.error(error_msg)
                self.logger.error(error_msg)
                return None
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with self.connection_pool.get_connection(timeout=30) as conn:
                    with conn.cursor() as cursor:
                        sql = """
                        INSERT INTO files (filename, file_size, line_count, file_type, start_at, end_at,
                                         succeed_count, succeed_bytes, failed_count, cost, import_time)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        cursor.execute(sql, (
                            filename,
                            file_size,
                            line_count,
                            file_type,
                            start_at,
                            end_at,
                            succeed_count,
                            succeed_bytes,
                            failed_count,
                            cost,
                            datetime.now()
                        ))
                        return cursor.lastrowid
            except Exception as e:
                # 检查是否为重复键错误
                if "Duplicate entry" in str(e) and "for key 'filename'" in str(e):
                    # 查询已存在记录的ID
                    try:
                        with self.connection_pool.get_connection(timeout=10) as conn:
                            with conn.cursor() as cursor:
                                cursor.execute("SELECT id FROM files WHERE filename = %s", (filename,))
                                result = cursor.fetchone()
                                if result:
                                    self.console.info(f"文件 {filename} 已存在于数据库中，返回已存在记录ID: {result[0]}")
                                    return result[0]
                    except Exception as query_e:
                        self.console.error(f"查询已存在文件记录失败: {str(query_e)}")
                        self.logger.error(f"查询已存在文件记录失败: {str(query_e)}")
                    # 对于重复键错误，不再显示错误信息，直接跳出重试循环
                    break
                
                error_msg = f"插入文件记录失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}"
                self.console.error(error_msg)
                self.logger.error(error_msg)
                if attempt < max_retries - 1:
                    time.sleep(1)
                else:
                    return None
    
    def insert_log_contents(self, file_id: int, log_file: str, log_entries: List[Dict[str, Any]]) -> bool:
        """批量插入日志内容
        
        Args:
            file_id: 文件ID
            log_file: 日志文件名
            log_entries: 日志条目列表
            
        Returns:
            bool: 插入是否成功
        """
        if not log_entries:
            return True
        
        if not self._pool_initialized:
            try:
                self._initialize_connection_pool()
            except Exception as e:
                error_msg = f"初始化连接池失败: {str(e)}"
                self.console.error(error_msg)
                self.logger.error(error_msg)
                return False
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with self.connection_pool.get_connection(timeout=30) as conn:
                    with conn.cursor() as cursor:
                        sql = """
                        INSERT INTO contents (
                            file_id, log_file, log_timestamp, file_size, md5_hash,
                            src, dst, cost, status_code, success_message,
                            error_code, error_message, request_id, log_type
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        
                        # 处理时区信息的辅助函数
                        def _normalize_datetime(dt):
                            """将带时区的datetime转换为naive datetime，保持显示的时间值不变"""
                            if dt is None:
                                return None
                            if dt.tzinfo is not None:
                                # 移除时区信息，保持时间值不变
                                return dt.replace(tzinfo=None)
                            return dt
                        
                        data = []
                        for entry in log_entries:
                            data.append((
                                file_id,
                                log_file,
                                _normalize_datetime(entry.get('log_timestamp')),
                                entry.get('file_size'),
                                entry.get('md5_hash'),
                                entry.get('src'),
                                entry.get('dst'),
                                entry.get('cost'),
                                entry.get('status_code'),
                                entry.get('success_message'),
                                entry.get('error_code'),
                                entry.get('error_message'),
                                entry.get('request_id'),
                                entry.get('log_type', 'success')
                            ))
                        
                        cursor.executemany(sql, data)
                        self.logger.info(f"成功插入 {len(log_entries)} 条日志记录")
                        return True
            except Exception as e:
                error_msg = f"插入日志内容失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}"
                self.console.error(error_msg)
                self.logger.error(error_msg)
                if attempt < max_retries - 1:
                    time.sleep(1)
                else:
                    return False
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """获取连接池统计信息"""
        if self.connection_pool:
            return self.connection_pool.get_stats()
        return {'error': '连接池未初始化'}
    
    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            if not self._pool_initialized:
                self._initialize_connection_pool()
            
            with self.connection_pool.get_connection(timeout=5) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
            return True
        except Exception as e:
            error_msg = f"数据库连接测试失败: {str(e)}"
            self.console.error(error_msg)
            self.logger.error(error_msg)
            return False
    
    def __enter__(self):
        """上下文管理器入口"""
        if not self._pool_initialized:
            self._initialize_connection_pool()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.disconnect()