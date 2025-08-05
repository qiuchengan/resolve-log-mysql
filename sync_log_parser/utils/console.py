#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
控制台输出工具模块

提供彩色控制台输出功能。
"""

import sys
from datetime import datetime
from typing import Optional

try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)  # 自动重置颜色
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False
    # 如果colorama不可用，定义空的颜色常量
    class _DummyColor:
        def __getattr__(self, name):
            return ''
    
    Fore = _DummyColor()
    Back = _DummyColor()
    Style = _DummyColor()


class ConsoleOutput:
    """控制台输出类"""
    
    def __init__(self, enable_color: bool = True, enable_timestamp: bool = True):
        """初始化控制台输出
        
        Args:
            enable_color: 是否启用彩色输出
            enable_timestamp: 是否显示时间戳
        """
        self.enable_color = enable_color and COLORAMA_AVAILABLE
        self.enable_timestamp = enable_timestamp
    
    def _format_message(self, level: str, message: str, color: str = '') -> str:
        """格式化消息
        
        Args:
            level: 日志级别
            message: 消息内容
            color: 颜色代码
            
        Returns:
            格式化后的消息
        """
        timestamp = ''
        if self.enable_timestamp:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        if self.enable_color and color:
            if timestamp:
                return f"{timestamp} {color}[{level}]{Style.RESET_ALL} {message}"
            else:
                return f"{color}[{level}]{Style.RESET_ALL} {message}"
        else:
            if timestamp:
                return f"{timestamp} [{level}] {message}"
            else:
                return f"[{level}] {message}"
    
    def info(self, message: str):
        """输出信息消息
        
        Args:
            message: 消息内容
        """
        formatted = self._format_message('INFO', message, Fore.CYAN)
        print(formatted)
    
    def success(self, message: str):
        """输出成功消息
        
        Args:
            message: 消息内容
        """
        formatted = self._format_message('SUCCESS', message, Fore.GREEN)
        print(formatted)
    
    def warning(self, message: str):
        """输出警告消息
        
        Args:
            message: 消息内容
        """
        formatted = self._format_message('SKIP', message, Fore.YELLOW)
        print(formatted)
    
    def error(self, message: str):
        """输出错误消息
        
        Args:
            message: 消息内容
        """
        formatted = self._format_message('ERROR', message, Fore.RED)
        print(formatted, file=sys.stderr)
    
    def process(self, message: str):
        """输出处理中消息
        
        Args:
            message: 消息内容
        """
        formatted = self._format_message('PROCESS', message, Fore.WHITE)
        print(formatted)
    
    def debug(self, message: str):
        """输出调试消息
        
        Args:
            message: 消息内容
        """
        formatted = self._format_message('DEBUG', message, Fore.MAGENTA)
        print(formatted)
    
    def print_separator(self, char: str = '-', length: int = 50):
        """打印分隔线
        
        Args:
            char: 分隔符字符
            length: 分隔线长度
        """
        print(char * length)
    
    def print_header(self, title: str):
        """打印标题头
        
        Args:
            title: 标题内容
        """
        self.print_separator('=')
        if self.enable_color:
            print(f"{Fore.CYAN}{Style.BRIGHT}{title.center(50)}{Style.RESET_ALL}")
        else:
            print(title.center(50))
        self.print_separator('=')
    
    def print_table_row(self, columns: list, widths: list):
        """打印表格行
        
        Args:
            columns: 列数据
            widths: 列宽度
        """
        row = ''
        for i, (col, width) in enumerate(zip(columns, widths)):
            row += str(col).ljust(width)
            if i < len(columns) - 1:
                row += ' | '
        print(row)
    
    def clear_line(self):
        """清除当前行"""
        print('\r' + ' ' * 80 + '\r', end='', flush=True)
    
    def print_progress(self, current: int, total: int, prefix: str = 'Progress'):
        """打印进度条
        
        Args:
            current: 当前进度
            total: 总数
            prefix: 前缀文本
        """
        if total == 0:
            return
        
        percent = (current / total) * 100
        bar_length = 30
        filled_length = int(bar_length * current // total)
        bar = '█' * filled_length + '-' * (bar_length - filled_length)
        
        progress_text = f'\r{prefix}: |{bar}| {current}/{total} ({percent:.1f}%)'
        print(progress_text, end='', flush=True)
        
        if current == total:
            print()  # 换行