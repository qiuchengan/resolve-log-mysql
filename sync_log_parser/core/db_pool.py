#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库连接池模块

提供数据库连接池管理、自动重连和健康检查功能。
"""

import pymysql
import threading
import time
import logging
from queue import Queue, Empty, Full
from typing import Dict, Any, Optional
from contextlib import contextmanager
from datetime import datetime, timedelta


class DatabaseConnection:
    """数据库连接包装器"""
    
    def __init__(self, connection, created_at: datetime):
        self.connection = connection
        self.created_at = created_at
        self.last_used = created_at
        self.is_valid = True
    
    def ping(self) -> bool:
        """检查连接是否有效"""
        try:
            self.connection.ping(reconnect=False)
            self.last_used = datetime.now()
            return True
        except Exception:
            self.is_valid = False
            return False
    
    def close(self):
        """关闭连接"""
        try:
            if self.connection:
                self.connection.close()
        except Exception:
            pass
        finally:
            self.is_valid = False


class DatabaseConnectionPool:
    """数据库连接池"""
    
    def __init__(self, db_config: Dict[str, Any], 
                 min_connections: int = 2, 
                 max_connections: int = 10,
                 max_idle_time: int = 3600,  # 1小时
                 health_check_interval: int = 300):  # 5分钟
        """
        初始化连接池
        
        Args:
            db_config: 数据库配置
            min_connections: 最小连接数
            max_connections: 最大连接数
            max_idle_time: 最大空闲时间（秒）
            health_check_interval: 健康检查间隔（秒）
        """
        self.db_config = db_config
        self.min_connections = min_connections
        self.max_connections = max_connections
        self.max_idle_time = max_idle_time
        self.health_check_interval = health_check_interval
        
        self._pool = Queue(maxsize=max_connections)
        self._active_connections = 0
        self._lock = threading.RLock()
        self._logger = logging.getLogger(__name__)
        
        # 健康检查线程
        self._health_check_thread = None
        self._stop_health_check = threading.Event()
        
        # 初始化连接池
        self._initialize_pool()
        self._start_health_check()
    
    def _create_connection(self) -> DatabaseConnection:
        """创建新的数据库连接"""
        try:
            connection = pymysql.connect(
                host=self.db_config['host'],
                port=self.db_config['port'],
                user=self.db_config['user'],
                password=self.db_config['password'],
                database=self.db_config['database'],
                charset=self.db_config['charset'],
                autocommit=True,
                connect_timeout=10,
                read_timeout=30,
                write_timeout=30
            )
            
            db_conn = DatabaseConnection(connection, datetime.now())
            self._logger.debug(f"创建新的数据库连接: {id(db_conn)}")
            return db_conn
            
        except Exception as e:
            self._logger.error(f"创建数据库连接失败: {e}")
            raise
    
    def _initialize_pool(self):
        """初始化连接池"""
        with self._lock:
            for _ in range(self.min_connections):
                try:
                    db_conn = self._create_connection()
                    self._pool.put_nowait(db_conn)
                    self._active_connections += 1
                except Exception as e:
                    self._logger.error(f"初始化连接池失败: {e}")
                    break
        
        self._logger.info(f"连接池初始化完成，当前连接数: {self._active_connections}")
    
    def _start_health_check(self):
        """启动健康检查线程"""
        self._health_check_thread = threading.Thread(
            target=self._health_check_worker,
            daemon=True
        )
        self._health_check_thread.start()
        self._logger.info("数据库健康检查线程已启动")
    
    def _health_check_worker(self):
        """健康检查工作线程"""
        while not self._stop_health_check.wait(self.health_check_interval):
            try:
                self._perform_health_check()
            except Exception as e:
                self._logger.error(f"健康检查失败: {e}")
    
    def _perform_health_check(self):
        """执行健康检查"""
        current_time = datetime.now()
        connections_to_remove = []
        
        # 临时存储有效连接
        valid_connections = []
        
        with self._lock:
            # 检查池中的所有连接
            while not self._pool.empty():
                try:
                    db_conn = self._pool.get_nowait()
                    
                    # 检查连接是否过期
                    if (current_time - db_conn.last_used).seconds > self.max_idle_time:
                        connections_to_remove.append(db_conn)
                        continue
                    
                    # 检查连接是否有效
                    if not db_conn.ping():
                        connections_to_remove.append(db_conn)
                        continue
                    
                    valid_connections.append(db_conn)
                    
                except Empty:
                    break
            
            # 关闭无效连接
            for db_conn in connections_to_remove:
                db_conn.close()
                self._active_connections -= 1
            
            # 将有效连接放回池中
            for db_conn in valid_connections:
                try:
                    self._pool.put_nowait(db_conn)
                except Full:
                    # 池已满，关闭多余连接
                    db_conn.close()
                    self._active_connections -= 1
            
            # 确保最小连接数
            while self._active_connections < self.min_connections:
                try:
                    db_conn = self._create_connection()
                    self._pool.put_nowait(db_conn)
                    self._active_connections += 1
                except Exception as e:
                    self._logger.error(f"补充连接失败: {e}")
                    break
        
        if connections_to_remove:
            self._logger.info(f"健康检查完成，移除 {len(connections_to_remove)} 个无效连接")
    
    @contextmanager
    def get_connection(self, timeout: int = 30):
        """获取数据库连接（上下文管理器）"""
        db_conn = None
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # 尝试从池中获取连接
                with self._lock:
                    if not self._pool.empty():
                        db_conn = self._pool.get_nowait()
                        
                        # 检查连接是否有效
                        if db_conn.ping():
                            break
                        else:
                            # 连接无效，关闭并重试
                            db_conn.close()
                            self._active_connections -= 1
                            db_conn = None
                    
                    # 如果池为空且未达到最大连接数，创建新连接
                    elif self._active_connections < self.max_connections:
                        db_conn = self._create_connection()
                        self._active_connections += 1
                        break
                
                # 如果没有可用连接，等待一下
                time.sleep(0.1)
                
            except Exception as e:
                self._logger.error(f"获取数据库连接失败: {e}")
                time.sleep(0.5)
        
        if not db_conn:
            raise Exception(f"无法在 {timeout} 秒内获取数据库连接")
        
        try:
            yield db_conn.connection
        finally:
            # 将连接放回池中
            with self._lock:
                if db_conn.is_valid:
                    try:
                        self._pool.put_nowait(db_conn)
                    except Full:
                        # 池已满，关闭连接
                        db_conn.close()
                        self._active_connections -= 1
                else:
                    # 连接无效，关闭并减少计数
                    db_conn.close()
                    self._active_connections -= 1
    
    def close_all(self):
        """关闭所有连接"""
        # 停止健康检查
        self._stop_health_check.set()
        if self._health_check_thread:
            self._health_check_thread.join(timeout=5)
        
        with self._lock:
            # 关闭池中的所有连接
            while not self._pool.empty():
                try:
                    db_conn = self._pool.get_nowait()
                    db_conn.close()
                except Empty:
                    break
            
            self._active_connections = 0
        
        self._logger.info("所有数据库连接已关闭")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取连接池统计信息"""
        with self._lock:
            return {
                'total_connections': self._active_connections,
                'active_connections': self._active_connections - self._pool.qsize(),
                'idle_connections': self._pool.qsize(),
                'max_connections': self.max_connections,
                'min_connections': self.min_connections
            }