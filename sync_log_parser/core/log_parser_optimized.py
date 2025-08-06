#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
优化的日志解析器模块
提供基于逗号分隔的高效解析方案和原有正则表达式方案
"""

import re
import os
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
import logging

logger = logging.getLogger(__name__)

class OptimizedLogParser:
    """
    优化的日志解析器类
    支持两种解析模式：
    1. 基于逗号分隔的高效解析（默认）
    2. 基于正则表达式的解析（兼容模式）
    """
    
    def __init__(self, use_regex=False, convert_tz=False):
        """
        初始化解析器
        
        Args:
            use_regex: 是否使用正则表达式解析，默认False使用逗号分隔解析
            convert_tz: 是否转换时区，默认False不转换（提高效率）
        """
        self.use_regex = use_regex
        self.convert_tz = convert_tz
        
        # 东8区时区
        self.china_tz = timezone(timedelta(hours=8))
        
        # 如果使用正则表达式模式，初始化正则模式
        if self.use_regex:
            self._init_regex_patterns()
        
        # 首尾统计信息的正则表达式（两种模式都需要）
        self.start_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+Start at ([^,]+)')
        self.end_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+End at ([^,]+), cost \[(\d+)\]')
        self.succeed_count_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+Succeed count: (\d+)/(\d+)')
        self.succeed_bytes_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+Succeed bytes: ([\d.]+)(\w+)/([\d.]+)(\w+)')
        self.failed_count_pattern = re.compile(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+Failed count: (\d+)/(\d+)')
        self.cost_pattern = re.compile(r'cost \[(\d+)\]')
        self.format_line_pattern = re.compile(r'\[file size[^\]]*\]')
    
    def _init_regex_patterns(self):
        """
        初始化正则表达式模式（兼容模式）
        """
        # 成功日志正则模式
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
        
        # 简化的成功日志模式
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
    
    def _convert_timestamp_to_china(self, timestamp_str: str) -> datetime:
        """
        根据配置决定是否将UTC时间戳转换为东8区时间，保留时区标志
        
        Args:
            timestamp_str: UTC时间戳字符串，格式如 '2025-03-25T14:12:30Z'
            
        Returns:
            datetime: 根据convert_tz配置返回带时区信息的UTC时间或东8区时间
        """
        try:
            # 解析UTC时间
            utc_time = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            
            # 根据convert_tz配置决定是否转换时区
            if self.convert_tz:
                # 转换为东8区时间，保留时区信息
                china_time = utc_time.astimezone(self.china_tz)
                return china_time  # 保留时区信息 (+08:00)
            else:
                # 不转换时区，返回UTC时间，保留时区信息
                return utc_time  # 保留时区信息 (+00:00)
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
                'total_entries': len(log_entries),
                'parse_method': 'regex' if self.use_regex else 'comma_split'
            }
            
        except Exception as e:
            logger.error(f"解析文件 {file_path} 失败: {e}")
            return {
                'file_info': self._get_file_info(file_path),
                'log_entries': [],
                'total_entries': 0,
                'error': str(e),
                'parse_method': 'regex' if self.use_regex else 'comma_split'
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
        if self.use_regex:
            return self._parse_success_line_regex(line)
        else:
            return self._parse_success_line_comma_split(line)
    
    def _parse_failed_line(self, line: str) -> Optional[Dict[str, Any]]:
        """
        解析失败日志行
        
        Args:
            line: 日志行内容
            
        Returns:
            Dict: 解析后的条目，如果解析失败返回None
        """
        if self.use_regex:
            return self._parse_failed_line_regex(line)
        else:
            return self._parse_failed_line_comma_split(line)
    
    def _parse_success_line_comma_split(self, line: str) -> Optional[Dict[str, Any]]:
        """
        使用逗号分隔方式解析成功日志行
        
        成功日志格式:
        timestamp file_size, md5, src --> dst, cost [xx], status [xx], success message [xx], request id [xx]
        
        Args:
            line: 日志行内容
            
        Returns:
            Dict: 解析后的条目，如果解析失败返回None
        """
        try:
            # 首先分离时间戳和其余部分
            parts = line.split(' ', 1)
            if len(parts) < 2:
                logger.warning(f"无法解析成功日志行（格式错误）: {line}")
                return None
            
            timestamp_str = parts[0]
            remaining = parts[1]
            
            # 按逗号分割剩余部分
            comma_parts = [part.strip() for part in remaining.split(',')]
            
            if len(comma_parts) < 6:
                logger.warning(f"无法解析成功日志行（字段不足）: {line}")
                return None
            
            # 解析各个字段
            file_size = comma_parts[0]
            md5_hash = comma_parts[1]
            
            # 处理 "src --> dst" 字段
            src_dst = comma_parts[2]
            src, dst = self._parse_src_dst(src_dst)
            if not src or not dst:
                logger.warning(f"无法解析src-->dst字段: {src_dst}")
                return None
            
            # 解析带方括号的字段
            cost = self._extract_bracket_content(comma_parts[3], 'cost')
            status_code = self._extract_bracket_content(comma_parts[4], 'status')
            success_message = self._extract_bracket_content(comma_parts[5], 'success message')
            
            # request id 可能在最后一个字段或者单独的字段中
            request_id = ''
            if len(comma_parts) > 6:
                request_id = self._extract_bracket_content(comma_parts[6], 'request id')
            else:
                # 尝试从最后一个字段中提取
                last_part = comma_parts[5]
                if 'request id' in last_part:
                    parts_split = last_part.split('request id')
                    if len(parts_split) == 2:
                        success_message = self._extract_bracket_content(parts_split[0], 'success message')
                        request_id = self._extract_bracket_content('request id' + parts_split[1], 'request id')
            
            return {
                'log_timestamp': self._convert_timestamp_to_china(timestamp_str),
                'file_size': file_size,
                'md5_hash': md5_hash,
                'src': src,
                'dst': dst,
                'cost': cost,
                'status_code': status_code,
                'success_message': success_message,
                'request_id': request_id,
                'error_code': '',
                'error_message': ''
            }
            
        except Exception as e:
            logger.warning(f"解析成功日志行失败: {line}, 错误: {e}")
            return None
    
    def _parse_failed_line_comma_split(self, line: str) -> Optional[Dict[str, Any]]:
        """
        使用逗号分隔方式解析失败日志行
        
        失败日志格式:
        timestamp file_size, src --> dst, cost, status, error_code, error message [xx], request_id
        
        Args:
            line: 日志行内容
            
        Returns:
            Dict: 解析后的条目，如果解析失败返回None
        """
        try:
            # 首先分离时间戳和其余部分
            parts = line.split(' ', 1)
            if len(parts) < 2:
                logger.warning(f"无法解析失败日志行（格式错误）: {line}")
                return None
            
            timestamp_str = parts[0]
            remaining = parts[1]
            
            # 按逗号分割剩余部分
            comma_parts = [part.strip() for part in remaining.split(',')]
            
            if len(comma_parts) < 6:
                logger.warning(f"无法解析失败日志行（字段不足）: {line}")
                return None
            
            # 解析各个字段
            file_size = comma_parts[0]
            
            # 处理 "src --> dst" 字段
            src_dst = comma_parts[1]
            src, dst = self._parse_src_dst(src_dst)
            if not src or not dst:
                logger.warning(f"无法解析src-->dst字段: {src_dst}")
                return None
            
            cost = comma_parts[2]
            status_code = comma_parts[3]
            error_code = comma_parts[4]
            
            # 解析error message
            error_message = self._extract_bracket_content(comma_parts[5], 'error message')
            
            # request_id 通常在最后
            request_id = ''
            if len(comma_parts) > 6:
                request_id = comma_parts[6].strip()
            
            return {
                'log_timestamp': self._convert_timestamp_to_china(timestamp_str),
                'file_size': file_size,
                'md5_hash': '',
                'src': src,
                'dst': dst,
                'cost': cost,
                'status_code': status_code,
                'error_code': error_code,
                'error_message': error_message,
                'request_id': request_id,
                'success_message': ''
            }
            
        except Exception as e:
            logger.warning(f"解析失败日志行失败: {line}, 错误: {e}")
            return None
    
    def _parse_src_dst(self, src_dst_str: str) -> tuple:
        """
        解析 "src --> dst" 字段
        
        Args:
            src_dst_str: 包含src和dst的字符串
            
        Returns:
            tuple: (src, dst)
        """
        try:
            if ' --> ' in src_dst_str:
                parts = src_dst_str.split(' --> ')
                if len(parts) == 2:
                    return parts[0].strip(), parts[1].strip()
            
            logger.warning(f"无法解析src-->dst: {src_dst_str}")
            return None, None
        except Exception as e:
            logger.warning(f"解析src-->dst失败: {src_dst_str}, 错误: {e}")
            return None, None
    
    def _extract_bracket_content(self, text: str, field_name: str) -> str:
        """
        从带方括号的字段中提取内容
        
        Args:
            text: 包含方括号的文本
            field_name: 字段名称（用于日志）
            
        Returns:
            str: 提取的内容
        """
        try:
            # 查找方括号内容
            start = text.find('[')
            end = text.find(']')
            
            if start != -1 and end != -1 and end > start:
                return text[start+1:end].strip()
            
            # 如果没有方括号，返回去除字段名后的内容
            if field_name in text:
                return text.replace(field_name, '').strip()
            
            return text.strip()
            
        except Exception as e:
            logger.warning(f"提取方括号内容失败: {text}, 字段: {field_name}, 错误: {e}")
            return text.strip()
    
    def _parse_success_line_regex(self, line: str) -> Optional[Dict[str, Any]]:
        """
        使用正则表达式解析成功日志行（兼容模式）
        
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
    
    def _parse_failed_line_regex(self, line: str) -> Optional[Dict[str, Any]]:
        """
        使用正则表达式解析失败日志行（兼容模式）
        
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
            'success_rate': (success_count / total * 100) if total > 0 else 0,
            'parse_method': 'regex' if self.use_regex else 'comma_split'
        }