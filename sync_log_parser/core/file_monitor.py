#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件监控模块

使用watchdog库实时监控文件变化，检测sync日志文件并进行处理。
"""

import os
import time
import threading
from pathlib import Path
from typing import Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent

from core.log_parser_optimized import OptimizedLogParser
from core.file_manager import FileManager
from core.database import DatabaseManager
from utils.console import ConsoleOutput
from utils.logger import LoggerMixin


class SyncFileHandler(FileSystemEventHandler, LoggerMixin):
    """Sync文件事件处理器"""
    
    def __init__(self, backup_dir: Path, db_manager: DatabaseManager, console: ConsoleOutput, settings, enable_database: bool = True):
        """初始化文件事件处理器
        
        Args:
            backup_dir: 备份目录
            db_manager: 数据库管理器
            console: 控制台输出器
            settings: 配置对象
            enable_database: 是否启用数据库功能
        """
        super().__init__()
        self.backup_dir = backup_dir
        self.db_manager = db_manager if enable_database else None
        self.console = console
        self.settings = settings
        # 使用OptimizedLogParser，传入配置参数
        self.log_parser = OptimizedLogParser(
            use_regex=settings.get_use_regex(),
            convert_tz=settings.get_convert_tz()
        )
        self.file_manager = FileManager(backup_dir)
        self.enable_database = enable_database
        
        # 处理中的文件集合，避免重复处理
        self._processing_files = set()
        self._processing_lock = threading.Lock()
    
    def on_created(self, event: FileSystemEvent):
        """文件创建事件
        
        Args:
            event: 文件系统事件
        """
        if not event.is_directory:
            self._process_file(event.src_path)
    
    def on_moved(self, event: FileSystemEvent):
        """文件移动事件
        
        Args:
            event: 文件系统事件
        """
        if not event.is_directory:
            self._process_file(event.dest_path)
    
    def on_modified(self, event: FileSystemEvent):
        """文件修改事件
        
        Args:
            event: 文件系统事件
        """
        # 对于修改事件，我们需要谨慎处理，避免处理正在写入的文件
        if not event.is_directory:
            # 延迟处理，确保文件写入完成
            threading.Timer(2.0, self._process_file, args=[event.src_path]).start()
    
    def _process_file(self, file_path_str: str):
        """处理文件
        
        Args:
            file_path_str: 文件路径字符串
        """
        file_path = Path(file_path_str)
        filename = file_path.name
        
        # 检查文件是否存在
        if not file_path.exists():
            return
        
        # 检查是否为sync文件
        if not self._is_sync_file(filename):
            return
        
        # 检查是否正在处理中
        with self._processing_lock:
            if filename in self._processing_files:
                return
            self._processing_files.add(filename)
        
        try:
            # 等待文件写入完成
            if not self.file_manager.wait_for_file_ready(file_path, timeout=30):
                self.console.warning(f"{filename} 文件被锁定，跳过处理")
                return
            
            # 检查文件是否已处理（仅在启用数据库时）
            if self.enable_database and self.db_manager:
                is_processed, check_success = self.db_manager.is_file_processed(filename)
                if not check_success:
                    self.console.error(f"检查文件处理状态失败: {filename}")
                    # 数据库检查失败时，继续处理文件而不是跳过
                    self.console.warning(f"由于数据库检查失败，将继续处理文件: {filename}")
                elif is_processed:
                    self.console.info(f"文件 {filename} 已导入，跳过重复处理")
                    # 文件已存在于数据库，直接移动到备份目录
                    if self.file_manager.move_to_backup(file_path):
                        self.console.success(f"{filename} 已移动到备份目录")
                    else:
                        self.console.error(f"{filename} 移动到备份目录失败")
                    return
            
            self.console.process(f"正在导入 {filename}")
            
            # 解析日志文件
            parsed_result = self.log_parser.parse_file(file_path)
            
            if not parsed_result or 'log_entries' not in parsed_result:
                self.console.warning(f"解析文件失败或无有效数据: {file_path}")
                return
            
            file_info = parsed_result['file_info']
            log_entries = parsed_result['log_entries']
            
            if not log_entries:
                self.console.info(f"文件中没有找到有效的日志条目: {file_path}")
                return
            
            self.console.success(f"成功解析 {len(log_entries)} 条日志记录 (类型: {file_info['log_type']})")
            
            # 数据库写入逻辑
            db_write_success = False
            if self.enable_database and self.db_manager:
                try:
                    # 插入文件记录，使用新的字段
                    file_id = self.db_manager.insert_file_record(
                        filename=filename,
                        file_path=str(file_path),
                        file_size=file_info['file_size'],
                        file_type=file_info['log_type'],
                        line_count=file_info.get('line_count', len(log_entries)),
                        start_at=file_info.get('start_at'),
                        end_at=file_info.get('end_at'),
                        succeed_count=file_info.get('succeed_count', 0),
                        succeed_bytes=file_info.get('succeed_bytes', 0),
                        failed_count=file_info.get('failed_count', 0),
                        cost=file_info.get('cost')
                    )
                    
                    if file_id:
                        # 直接插入日志内容，不检查是否已存在
                        success = self.db_manager.insert_log_contents(
                            file_id=file_id,
                            log_file=filename,
                            log_entries=log_entries
                        )
                        
                        if success:
                            self.console.success(f"成功写入数据库: 文件ID {file_id}, {len(log_entries)} 条记录")
                            self.console.info(f"统计信息 - 成功: {file_info.get('succeed_count', 0)}, 失败: {file_info.get('failed_count', 0)}, 字节: {file_info.get('succeed_bytes', 0)}")
                            db_write_success = True
                        else:
                            self.console.error("插入日志内容失败")
                    else:
                        self.console.error("插入文件记录失败")
                        
                except Exception as e:
                    self.console.error(f"数据库操作失败: {e}")
                    self.log_error(f"数据库写入失败: {filename}", exc_info=True)
            else:
                self.console.warning("数据库功能未启用，跳过数据库写入")
                # 如果数据库功能未启用，认为处理成功
                db_write_success = True
            
            # 移动文件到备份目录（只有在数据库写入成功或数据库功能未启用时）
            if db_write_success:
                if self.file_manager.move_to_backup(file_path):
                    self.console.success(f"{filename} 导入完成")
                else:
                    self.console.error(f"{filename} 导入完成但移动到备份目录失败")
            else:
                self.console.error(f"{filename} 数据库写入失败，文件保留在原目录等待重试")
            
        except Exception as e:
            self.console.error(f"处理文件 {filename} 失败: {str(e)}")
            self.log_error(f"处理文件失败: {filename}", exc_info=True)
        
        finally:
            # 从处理中集合移除
            with self._processing_lock:
                self._processing_files.discard(filename)
    
    def _is_sync_file(self, filename: str) -> bool:
        """检查是否为sync文件
        
        Args:
            filename: 文件名
            
        Returns:
            True表示是sync文件，False表示不是
        """
        filename_lower = filename.lower()
        
        # 检查文件名是否包含sync关键字
        if 'sync' not in filename_lower:
            return False
        
        # 排除临时文件和隐藏文件
        if filename.startswith('.') or filename.endswith('.tmp'):
            return False
        
        # 排除正在写入的文件（某些系统会创建.part文件）
        if filename.endswith('.part'):
            return False
        
        return True
    
    def _determine_file_type(self, filename: str) -> str:
        """根据文件名确定文件类型
        
        Args:
            filename: 文件名
            
        Returns:
            文件类型: 'success', 'failed', 或 'unknown'
        """
        filename_lower = filename.lower()
        
        if 'succeed' in filename_lower or 'success' in filename_lower:
            return 'success'
        elif 'failed' in filename_lower or 'fail' in filename_lower or 'error' in filename_lower:
            return 'failed'
        else:
            return 'unknown'


class FileMonitor(LoggerMixin):
    """文件监控器"""
    
    def __init__(self, watch_dir: Path, backup_dir: Path, db_manager: DatabaseManager, console: ConsoleOutput, settings, enable_database: bool = True):
        """初始化文件监控器
        
        Args:
            watch_dir: 监控目录
            backup_dir: 备份目录
            db_manager: 数据库管理器
            console: 控制台输出器
            settings: 配置对象
            enable_database: 是否启用数据库功能
        """
        self.watch_dir = Path(watch_dir)
        self.backup_dir = Path(backup_dir)
        self.db_manager = db_manager if enable_database else None
        self.console = console
        self.settings = settings
        self.observer = Observer()
        self._is_running = False
        self.enable_database = enable_database
        
        # 确保目录存在
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        self.log_info(f"文件监控器初始化完成 - 监控目录: {self.watch_dir}")
    
    def start(self):
        """启动监控"""
        try:
            # 创建事件处理器
            event_handler = SyncFileHandler(
                self.backup_dir,
                self.db_manager,
                self.console,
                self.settings,
                self.enable_database
            )
            
            # 设置监控
            self.observer.schedule(
                event_handler,
                str(self.watch_dir),
                recursive=False
            )
            
            # 启动观察者
            self.observer.start()
            self._is_running = True
            
            self.console.info("文件监控服务已启动")
            self.log_info("文件监控服务启动成功")
            
            # 处理已存在的文件
            self._process_existing_files(event_handler)
            
        except Exception as e:
            self.console.error(f"启动文件监控失败: {str(e)}")
            self.log_error(f"启动文件监控失败: {str(e)}", exc_info=True)
            raise
    
    def stop(self):
        """停止监控"""
        try:
            if self._is_running:
                self.observer.stop()
                self.observer.join(timeout=10)  # 等待最多10秒
                self._is_running = False
                
                self.console.info("文件监控服务已停止")
                self.log_info("文件监控服务停止成功")
        except Exception as e:
            self.console.error(f"停止文件监控失败: {str(e)}")
            self.log_error(f"停止文件监控失败: {str(e)}", exc_info=True)
    
    def _process_existing_files(self, handler: SyncFileHandler):
        """处理已存在的文件
        
        Args:
            handler: 文件事件处理器
        """
        try:
            existing_files = list(self.watch_dir.glob('*sync*'))
            
            if existing_files:
                self.console.info(f"发现 {len(existing_files)} 个已存在的sync文件，开始处理...")
                
                for file_path in existing_files:
                    if file_path.is_file():
                        handler._process_file(str(file_path))
                        # 添加小延迟，避免过快处理
                        time.sleep(0.1)
                
                self.console.info("已存在文件处理完成")
            else:
                self.console.info("监控目录中没有发现sync文件")
                
        except Exception as e:
            self.console.error(f"处理已存在文件失败: {str(e)}")
            self.log_error(f"处理已存在文件失败: {str(e)}", exc_info=True)
    
    def is_running(self) -> bool:
        """检查监控是否正在运行
        
        Returns:
            True表示正在运行，False表示已停止
        """
        return self._is_running and self.observer.is_alive()
    
    def get_status(self) -> dict:
        """获取监控状态
        
        Returns:
            状态信息字典
        """
        return {
            'is_running': self.is_running(),
            'watch_directory': str(self.watch_dir),
            'backup_directory': str(self.backup_dir),
            'watch_dir_exists': self.watch_dir.exists(),
            'backup_dir_exists': self.backup_dir.exists()
        }
    
    def __enter__(self):
        """上下文管理器入口"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.stop()