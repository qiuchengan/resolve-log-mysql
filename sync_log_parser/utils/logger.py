#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志工具模块

提供标准的日志记录功能。
"""

import logging
import logging.handlers
import os
from pathlib import Path
from typing import Optional


def setup_logger(name: str = 'sync_parser', 
                 log_file: str = 'sync_parser.log',
                 level: str = 'INFO',
                 max_size: int = 10485760,  # 10MB
                 backup_count: int = 5,
                 log_dir: Optional[str] = None) -> logging.Logger:
    """设置日志记录器
    
    Args:
        name: 日志记录器名称
        log_file: 日志文件名
        level: 日志级别
        max_size: 日志文件最大大小（字节）
        backup_count: 备份文件数量
        log_dir: 日志目录，默认为当前目录
        
    Returns:
        配置好的日志记录器
    """
    # 创建日志记录器
    logger = logging.getLogger(name)
    
    # 如果已经配置过，直接返回
    if logger.handlers:
        return logger
    
    # 设置日志级别
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(log_level)
    
    # 创建日志目录
    if log_dir is None:
        log_dir = Path.cwd()
    else:
        log_dir = Path(log_dir)
    
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / log_file
    
    # 创建格式化器
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 创建文件处理器（带轮转）
    file_handler = logging.handlers.RotatingFileHandler(
        filename=str(log_path),
        maxBytes=max_size,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    
    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)  # 控制台只显示警告及以上级别
    console_handler.setFormatter(formatter)
    
    # 添加处理器到日志记录器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    # 防止日志传播到根日志记录器
    logger.propagate = False
    
    return logger


def get_logger(name: str = 'sync_parser') -> logging.Logger:
    """获取日志记录器
    
    Args:
        name: 日志记录器名称
        
    Returns:
        日志记录器
    """
    return logging.getLogger(name)


class LoggerMixin:
    """日志记录器混入类
    
    为其他类提供日志记录功能。
    """
    
    @property
    def logger(self) -> logging.Logger:
        """获取日志记录器"""
        if not hasattr(self, '_logger'):
            self._logger = get_logger(self.__class__.__name__)
        return self._logger
    
    def log_info(self, message: str):
        """记录信息日志"""
        self.logger.info(message)
    
    def log_warning(self, message: str):
        """记录警告日志"""
        self.logger.warning(message)
    
    def log_error(self, message: str, exc_info: bool = False):
        """记录错误日志"""
        self.logger.error(message, exc_info=exc_info)
    
    def log_debug(self, message: str):
        """记录调试日志"""
        self.logger.debug(message)
    
    def log_exception(self, message: str):
        """记录异常日志"""
        self.logger.exception(message)


def configure_logging_from_config(config_dict: dict) -> logging.Logger:
    """从配置字典配置日志
    
    Args:
        config_dict: 包含日志配置的字典
        
    Returns:
        配置好的日志记录器
    """
    return setup_logger(
        level=config_dict.get('level', 'INFO'),
        log_file=config_dict.get('file', 'sync_parser.log'),
        max_size=config_dict.get('max_size', 10485760),
        backup_count=config_dict.get('backup_count', 5)
    )