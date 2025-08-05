#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件管理模块

负责文件的移动、备份和管理操作。
"""

import os
import shutil
import logging
from pathlib import Path
from typing import Optional
from datetime import datetime
from utils.logger import LoggerMixin


class FileManager:
    """文件管理器"""
    
    def __init__(self, backup_dir: Path):
        """初始化文件管理器
        
        Args:
            backup_dir: 备份目录路径
        """
        self.backup_dir = Path(backup_dir)
        self.logger = logging.getLogger(__name__)
        
        # 确保备份目录存在
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    def move_to_backup(self, source_file: Path) -> bool:
        """将文件移动到备份目录
        
        Args:
            source_file: 源文件路径
            
        Returns:
            True表示移动成功，False表示失败
        """
        try:
            if not source_file.exists():
                self.logger.error(f"源文件不存在: {source_file}")
                return False
            
            # 生成目标文件路径
            target_file = self._generate_backup_path(source_file)
            
            # 确保目标目录存在
            target_file.parent.mkdir(parents=True, exist_ok=True)
            
            # 移动文件
            shutil.move(str(source_file), str(target_file))
            
            self.logger.info(f"文件已移动到备份目录: {source_file.name} -> {target_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"移动文件失败: {source_file} -> {str(e)}")
            return False
    
    def copy_to_backup(self, source_file: Path) -> bool:
        """将文件复制到备份目录
        
        Args:
            source_file: 源文件路径
            
        Returns:
            True表示复制成功，False表示失败
        """
        try:
            if not source_file.exists():
                self.logger.error(f"源文件不存在: {source_file}")
                return False
            
            # 生成目标文件路径
            target_file = self._generate_backup_path(source_file)
            
            # 确保目标目录存在
            target_file.parent.mkdir(parents=True, exist_ok=True)
            
            # 复制文件
            shutil.copy2(str(source_file), str(target_file))
            
            self.logger.info(f"文件已复制到备份目录: {source_file.name} -> {target_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"复制文件失败: {source_file} -> {str(e)}")
            return False
    
    def _generate_backup_path(self, source_file: Path) -> Path:
        """生成备份文件路径
        
        Args:
            source_file: 源文件路径
            
        Returns:
            备份文件路径
        """
        filename = source_file.name
        target_file = self.backup_dir / filename
        
        # 如果目标文件已存在，添加时间戳后缀
        if target_file.exists():
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            name_parts = filename.rsplit('.', 1)
            if len(name_parts) == 2:
                new_filename = f"{name_parts[0]}_{timestamp}.{name_parts[1]}"
            else:
                new_filename = f"{filename}_{timestamp}"
            target_file = self.backup_dir / new_filename
        
        return target_file
    
    def delete_file(self, file_path: Path) -> bool:
        """删除文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            True表示删除成功，False表示失败
        """
        try:
            if not file_path.exists():
                self.logger.warning(f"文件不存在，无需删除: {file_path}")
                return True
            
            file_path.unlink()
            self.logger.info(f"文件已删除: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"删除文件失败: {file_path} -> {str(e)}")
            return False
    
    def cleanup_old_backups(self, days: int = 30) -> int:
        """清理旧的备份文件
        
        Args:
            days: 保留天数，超过此天数的备份文件将被删除
            
        Returns:
            删除的文件数量
        """
        try:
            if not self.backup_dir.exists():
                return 0
            
            current_time = datetime.now()
            deleted_count = 0
            
            for file_path in self.backup_dir.rglob('*'):
                if file_path.is_file():
                    # 获取文件修改时间
                    file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                    age_days = (current_time - file_mtime).days
                    
                    if age_days > days:
                        if self.delete_file(file_path):
                            deleted_count += 1
            
            self.logger.info(f"清理完成，删除了 {deleted_count} 个旧备份文件")
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"清理备份文件失败: {str(e)}")
            return 0
    
    def get_backup_info(self) -> dict:
        """获取备份目录信息
        
        Returns:
            备份信息字典
        """
        try:
            if not self.backup_dir.exists():
                return {
                    'backup_dir': str(self.backup_dir),
                    'exists': False,
                    'file_count': 0,
                    'total_size': 0
                }
            
            file_count = 0
            total_size = 0
            
            for file_path in self.backup_dir.rglob('*'):
                if file_path.is_file():
                    file_count += 1
                    total_size += file_path.stat().st_size
            
            return {
                'backup_dir': str(self.backup_dir),
                'exists': True,
                'file_count': file_count,
                'total_size': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2)
            }
            
        except Exception as e:
            self.logger.error(f"获取备份信息失败: {str(e)}")
            return {
                'backup_dir': str(self.backup_dir),
                'exists': False,
                'error': str(e)
            }
    
    def ensure_directory_exists(self, directory: Path) -> bool:
        """确保目录存在
        
        Args:
            directory: 目录路径
            
        Returns:
            True表示目录存在或创建成功，False表示失败
        """
        try:
            directory.mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            self.logger.error(f"创建目录失败: {directory} -> {str(e)}")
            return False
    
    def is_file_locked(self, file_path: Path) -> bool:
        """检查文件是否被锁定（正在使用）
        
        Args:
            file_path: 文件路径
            
        Returns:
            True表示文件被锁定，False表示可以操作
        """
        try:
            # 尝试以独占模式打开文件
            with open(file_path, 'r+b') as f:
                pass
            return False
        except (IOError, OSError):
            return True
    
    def wait_for_file_ready(self, file_path: Path, timeout: int = 30) -> bool:
        """等待文件准备就绪（不被锁定）
        
        Args:
            file_path: 文件路径
            timeout: 超时时间（秒）
            
        Returns:
            True表示文件准备就绪，False表示超时
        """
        import time
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if not self.is_file_locked(file_path):
                return True
            time.sleep(0.5)
        
        return False