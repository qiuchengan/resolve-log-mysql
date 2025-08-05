#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试文件监控功能
"""

import sys
import os
import time
import threading
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.file_monitor import FileMonitor
from config.settings import Settings
from utils.console import ConsoleOutput

def test_file_monitor():
    """测试文件监控功能"""
    console = ConsoleOutput()
    
    console.print_header("Sync日志解析系统 - 文件监控测试")
    
    try:
        # 初始化配置
        settings = Settings()
        
        console.info("正在初始化文件监控...")
        
        # 创建文件监控器（不连接数据库）
        monitor = FileMonitor(
            watch_dir=settings.watch_directory,
            backup_dir=settings.backup_directory,
            db_manager=None,
            console=console,
            enable_database=False
        )
        
        console.info(f"监控目录: {settings.watch_directory}")
        console.info(f"备份目录: {settings.backup_directory}")
        
        # 启动监控（在后台线程中）
        def start_monitor():
            try:
                monitor.start()
            except Exception as e:
                console.error(f"监控启动失败: {str(e)}")
        
        monitor_thread = threading.Thread(target=start_monitor, daemon=True)
        monitor_thread.start()
        
        console.success("文件监控已启动")
        console.info("监控将运行5秒钟...")
        
        # 等待5秒
        time.sleep(5)
        
        # 停止监控
        console.info("正在停止文件监控...")
        monitor.stop()
        
        console.success("文件监控测试完成!")
        return True
        
    except Exception as e:
        console.error(f"文件监控测试失败: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_file_monitor()
    sys.exit(0 if success else 1)