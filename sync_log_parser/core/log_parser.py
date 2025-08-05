#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志解析器模块
负责解析sync日志文件，提取结构化数据
"""

import re
import os
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
import logging

logger = logging.getLogger(__name__)

class LogParser:
    """
    日志解析器类
    解析sync成功和失败日志文件
    """
    
    def __init__(self):
        # 东8区时区
        self.china_tz = timezone(timedelta(hours=8))
        
        # 成功日志正则模式
        # 格式: timestamp file_size, md5, src --> dst, cost [xx], status [xx], success message [xx], request id [xx]
        self.success_pattern = re.compile(
            r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+'
            r'([^,]+),\s*'
            r'([^,]+),\s*'
            r'(.+?)\s+-->\s+(.+?),\s*'
            r'cost\s*\[([^\]]+)\],\s*'
            r'status\s*\[([^\]]+)\],\s*'
            r'success\s+message\s*\[([^\]]+)\],\s*'
            r'request\s+id\s*\[([^\]]+)\]'
        )
        
        # 失败日志正则模式  
        # 格式: timestamp file_size, src --> dst, cost, status, error_code, error message [xx], request_id
        self.failed_pattern = re.compile(
            r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+'
            r'([^,]+),\s*'
            r'(.+?)\s+-->\s+(.+?),\s*'
            r'([^,]+),\s*'
            r'([^,]+),\s*'
            r'([^,]+),\s*'
            r'error\s+message\s*\[([^\]]+)\],\s*'
            r'(.*)'
        )
        
        # 简化的成功日志模式（没有cost和status的情况）
        self.simple_success_pattern = re.compile(
            r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+'
            r'([^,]+),\s*'
            r'([^,]+),\s*'
            r'(.+?)\s+-->\s+(.+?),\s*'
            r'([^,]+),\s*'
            r'([^,]+),\s*'
            r'success\s+message\s*\[([^\]]+)\],\s*'
            r'([^,\s]+)'
        )
        
        # 首尾统计信息的正则表达式
        self.start_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+Start at ([^,]+)')
        self.end_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+End at ([^,]+), cost \[(\d+)\]')
        self.succeed_count_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+Succeed count: (\d+)/(\d+)')
        self.succeed_bytes_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+Succeed bytes: ([\d.]+)(\w+)/([\d.]+)(\w+)')
        self.failed_count_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+Failed count: (\d+)/(\d+)')
        self.cost_pattern = re.compile(r'cost \[(\d+)\]')
        # 格式说明行的正则表达式
        self.format_line_pattern = re.compile(r'\[file size[^\]]*\]')
    
    def _convert_timestamp_to_china(self, timestamp_str: str) -> datetime:
        """
        将UTC时间戳转换为东8区时间
        
        Args:
            timestamp_str: UTC时间戳字符串，格式如 '2025-03-25T14:12:30Z'
            
        Returns:
            datetime: 东8区时间
        """
        try:
            # 解析UTC时间
            utc_time = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            # 转换为东8区时间
            china_time = utc_time.astimezone(self.china_tz)
            return china_time.replace(tzinfo=None)  # 移除时区信息，只保留本地时间
        except Exception as e:
            logger.warning(f"时间戳转换失败: {timestamp_str}, 错误: {e}")
            return None
    
    def _convert_bytes_to_int(self, size_str: str, unit: str) -> int:
        """
        将字节大小字符串转换为字节数
        
        Args:
            size_str: 大小数值字符串
            unit: 单位 (B, KB, MB, GB, TB)
            
        Returns:
            int: 字节数
        """
        try:
            size = float(size_str)
            unit = unit.upper()
            
            multipliers = {
                'B': 1,
                'KB': 1024,
                'MB': 1024 ** 2,
                'GB': 1024 ** 3,
                'TB': 1024 ** 4
            }
            
            return int(size * multipliers.get(unit, 1))
        except Exception as e:
            logger.warning(f"字节转换失败: {size_str} {unit}, 错误: {e}")
            return 0
    
    def parse_file(self, file_path: str) -> Dict[str, Any]:
        """
        解析日志文件
        
        Args:
            file_path: 日志文件路径
            
        Returns:
            Dict: 解析结果，包含文件信息和日志条目
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 获取文件基本信息
            file_info = self._get_file_info(file_path)
            
            # 解析首尾统计信息
            stats_info = self._parse_stats_info(content)
            file_info.update(stats_info)
            
            # 解析日志内容
            log_entries = self._parse_log_content(content, file_info['log_type'])
            
            # 更新实际日志条目数
            file_info['line_count'] = len(log_entries)
            
            return {
                'file_info': file_info,
                'log_entries': log_entries,
                'total_entries': len(log_entries)
            }
            
        except Exception as e:
            logger.error(f"解析文件 {file_path} 失败: {e}")
            return {
                'file_info': self._get_file_info(file_path),
                'log_entries': [],
                'total_entries': 0,
                'error': str(e)
            }
    
    def _get_file_info(self, file_path: str) -> Dict[str, Any]:
        """
        获取文件基本信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            Dict: 文件信息
        """
        filename = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)
        
        # 根据文件名判断日志类型
        if 'succeed' in filename.lower():
            log_type = 'success'
        elif 'failed' in filename.lower():
            log_type = 'failed'
        else:
            log_type = 'unknown'
        
        return {
            'filename': filename,
            'file_path': file_path,
            'file_size': file_size,
            'log_type': log_type
        }
    
    def _parse_stats_info(self, content: str) -> Dict[str, Any]:
        """
        解析日志文件的首尾统计信息
        
        Args:
            content: 日志文件内容
            
        Returns:
            Dict: 统计信息
        """
        stats = {
            'start_at': None,
            'end_at': None,
            'succeed_count': 0,
            'succeed_bytes': 0,
            'failed_count': 0,
            'cost': None
        }
        
        lines = content.strip().split('\n')
        
        # 解析开始时间（通常在第一行或前几行）
        for line in lines[:5]:
            match = self.start_pattern.search(line)
            if match:
                stats['start_at'] = self._convert_timestamp_to_china(match.group(1))
                break
        
        # 解析结束时间和统计信息（通常在最后几行）
        for line in lines[-10:]:
            # 结束时间
            match = self.end_pattern.search(line)
            if match:
                stats['end_at'] = self._convert_timestamp_to_china(match.group(1))
                stats['cost'] = int(match.group(3))
                continue
            
            # 成功数量
            match = self.succeed_count_pattern.search(line)
            if match:
                stats['succeed_count'] = int(match.group(2))
                continue
            
            # 成功字节数
            match = self.succeed_bytes_pattern.search(line)
            if match:
                size_str = match.group(2)
                unit = match.group(3)
                stats['succeed_bytes'] = self._convert_bytes_to_int(size_str, unit)
                continue
            
            # 失败数量
            match = self.failed_count_pattern.search(line)
            if match:
                stats['failed_count'] = int(match.group(2))
                continue
        
        return stats
    
    def _parse_log_content(self, content: str, log_type: str) -> List[Dict[str, Any]]:
        """
        解析日志内容
        
        Args:
            content: 日志文件内容
            log_type: 日志类型 ('success' 或 'failed')
            
        Returns:
            List[Dict]: 解析后的日志条目列表
        """
        entries = []
        lines = content.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 跳过统计信息行和格式说明行
            if (line.startswith('Start at') or line.startswith('End at') or 
                'count:' in line or 'bytes:' in line or 
                self.format_line_pattern.search(line) or
                'Start at' in line or 'End at' in line):
                continue
            
            if log_type == 'success':
                entry = self._parse_success_line(line)
            elif log_type == 'failed':
                entry = self._parse_failed_line(line)
            else:
                continue
            
            if entry:
                entry['log_type'] = log_type
                entries.append(entry)
        
        return entries
    
    def _parse_success_line(self, line: str) -> Optional[Dict[str, Any]]:
        """
        解析成功日志行
        
        Args:
            line: 日志行内容
            
        Returns:
            Dict: 解析后的条目，如果解析失败返回None
        """
        # 尝试完整格式匹配
        match = self.success_pattern.match(line)
        if match:
            return {
                'log_timestamp': self._convert_timestamp_to_china(match.group(1)),
                'file_size': match.group(2).strip(),
                'md5_hash': match.group(3).strip(),
                'src': match.group(4).strip(),
                'dst': match.group(5).strip(),
                'cost': match.group(6).strip(),
                'status_code': match.group(7).strip(),
                'success_message': match.group(8).strip(),
                'request_id': match.group(9).strip(),
                'error_code': '',
                'error_message': ''
            }
        
        # 尝试简化格式匹配
        match = self.simple_success_pattern.match(line)
        if match:
            return {
                'log_timestamp': self._convert_timestamp_to_china(match.group(1)),
                'file_size': match.group(2).strip(),
                'md5_hash': match.group(3).strip(),
                'src': match.group(4).strip(),
                'dst': match.group(5).strip(),
                'cost': match.group(6).strip(),
                'status_code': match.group(7).strip(),
                'success_message': match.group(8).strip(),
                'request_id': match.group(9).strip(),
                'error_code': '',
                'error_message': ''
            }
        
        logger.warning(f"无法解析成功日志行: {line}")
        return None
    
    def _parse_failed_line(self, line: str) -> Optional[Dict[str, Any]]:
        """
        解析失败日志行
        
        Args:
            line: 日志行内容
            
        Returns:
            Dict: 解析后的条目，如果解析失败返回None
        """
        match = self.failed_pattern.match(line)
        if match:
            return {
                'log_timestamp': self._convert_timestamp_to_china(match.group(1)),
                'file_size': match.group(2).strip(),
                'md5_hash': '',
                'src': match.group(3).strip(),
                'dst': match.group(4).strip(),
                'cost': match.group(5).strip(),
                'status_code': match.group(6).strip(),
                'error_code': match.group(7).strip(),
                'error_message': match.group(8).strip(),
                'request_id': match.group(9).strip(),
                'success_message': ''
            }
        
        logger.warning(f"无法解析失败日志行: {line}")
        return None
    
    def validate_entry(self, entry: Dict[str, Any]) -> bool:
        """
        验证日志条目的有效性
        
        Args:
            entry: 日志条目
            
        Returns:
            bool: 是否有效
        """
        required_fields = ['src', 'dst', 'log_type']
        
        for field in required_fields:
            if field not in entry or not entry[field]:
                return False
        
        return True
    
    def get_summary(self, entries: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取解析结果摘要
        
        Args:
            entries: 日志条目列表
            
        Returns:
            Dict: 摘要信息
        """
        total = len(entries)
        success_count = len([e for e in entries if e.get('log_type') == 'success'])
        failed_count = len([e for e in entries if e.get('log_type') == 'failed'])
        
        return {
            'total_entries': total,
            'success_count': success_count,
            'failed_count': failed_count,
            'success_rate': (success_count / total * 100) if total > 0 else 0
        }