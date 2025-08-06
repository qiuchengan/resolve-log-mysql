#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统配置模块

负责读取和管理系统配置信息。
"""

import os
import configparser
from pathlib import Path


class Settings:
    """系统配置管理类"""
    
    def __init__(self, config_file=None):
        """初始化配置
        
        Args:
            config_file: 配置文件路径，默认为项目根目录下的config.ini
        """
        if config_file is None:
            # 获取项目根目录
            project_root = Path(__file__).parent.parent
            config_file = project_root / 'config.ini'
        
        self.config_file = Path(config_file)
        self.config = configparser.ConfigParser()
        self._load_config()
    
    def _load_config(self):
        """加载配置文件"""
        if not self.config_file.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_file}")
        
        self.config.read(self.config_file, encoding='utf-8')
    
    @property
    def database_config(self):
        """获取数据库配置"""
        db_section = self.config['database']
        return {
            'host': db_section.get('host', 'localhost'),
            'port': db_section.getint('port', 3306),
            'user': db_section.get('user', 'root'),
            'password': db_section.get('password', ''),
            'database': db_section.get('database', 'obs_logs'),
            'charset': db_section.get('charset', 'utf8mb4')
        }
    
    @property
    def watch_directory(self):
        """获取监控目录"""
        return Path(self.config['directories'].get('watch_dir', './logfiles'))
    
    @property
    def backup_directory(self):
        """获取备份目录"""
        return Path(self.config['directories'].get('backup_dir', './logfiles.bak'))
    
    @property
    def logging_config(self):
        """获取日志配置"""
        log_section = self.config['logging']
        return {
            'level': log_section.get('level', 'INFO'),
            'file': log_section.get('file', 'sync_parser.log'),
            'max_size': log_section.getint('max_size', 10485760),
            'backup_count': log_section.getint('backup_count', 5)
        }
    
    def get(self, section, key, fallback=None):
        """获取配置项
        
        Args:
            section: 配置段名
            key: 配置键名
            fallback: 默认值
            
        Returns:
            配置值
        """
        return self.config.get(section, key, fallback=fallback)
    
    def getint(self, section, key, fallback=None):
        """获取整数配置项"""
        return self.config.getint(section, key, fallback=fallback)
    
    def getboolean(self, section, key, fallback=None):
        """获取布尔配置项"""
        return self.config.getboolean(section, key, fallback=fallback)
    
    def get_use_regex(self):
        """获取是否使用正则表达式解析配置"""
        use_regex_str = self.config.get('parser', 'useRegex', fallback='N')
        return use_regex_str.upper() == 'Y'
    
    def get_convert_tz(self):
        """获取是否转换时区配置"""
        convert_tz_str = self.config.get('parser', 'convertTZ', fallback='N')
        return convert_tz_str.upper() == 'Y'