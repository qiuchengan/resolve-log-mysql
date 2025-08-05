#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统综合测试脚本
"""

import sys
import os
import time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.console import ConsoleOutput
from core.log_parser import LogParser
from core.file_manager import FileManager
from config.settings import Settings

def test_all_components():
    """测试所有组件"""
    console = ConsoleOutput()
    
    console.print_header("Sync日志解析系统 - 综合功能测试")
    
    test_results = {
        'config_test': False,
        'parser_test': False,
        'file_manager_test': False,
        'monitor_test': False
    }
    
    # 1. 测试配置模块
    console.info("1. 测试配置模块...")
    try:
        settings = Settings()
        console.success(f"   ✓ 配置文件加载成功")
        console.info(f"   - 监控目录: {settings.watch_directory}")
        console.info(f"   - 备份目录: {settings.backup_directory}")
        test_results['config_test'] = True
    except Exception as e:
        console.error(f"   ✗ 配置模块测试失败: {str(e)}")
    
    # 2. 测试日志解析模块
    console.print_separator()
    console.info("2. 测试日志解析模块...")
    try:
        parser = LogParser()
        test_file = "test_data/backup/sync_test.log"
        
        if os.path.exists(test_file):
            results = parser.parse_file(test_file)
            console.success(f"   ✓ 日志解析成功")
            console.info(f"   - 成功记录: {results['success_count']} 条")
            console.info(f"   - 失败记录: {results['failure_count']} 条")
            console.info(f"   - 其他记录: {results['unknown_count']} 条")
            test_results['parser_test'] = True
        else:
            console.warning(f"   ? 测试文件不存在: {test_file}")
    except Exception as e:
        console.error(f"   ✗ 日志解析模块测试失败: {str(e)}")
    
    # 3. 测试文件管理模块
    console.print_separator()
    console.info("3. 测试文件管理模块...")
    try:
        file_manager = FileManager("test_data/backup")
        
        # 测试目录检查
        from pathlib import Path
        test_dir = Path("test_data/monitor")
        if file_manager.ensure_directory_exists(test_dir):
            console.success(f"   ✓ 目录检查功能正常")
        
        # 测试文件信息获取
        test_file = "test_data/backup/sync_test.log"
        if os.path.exists(test_file):
            info = file_manager.get_backup_info()
            console.success(f"   ✓ 文件信息获取功能正常")
            console.info(f"   - 备份目录文件数: {info['file_count']}")
            console.info(f"   - 备份目录大小: {info.get('total_size_mb', 0)} MB")
        
        test_results['file_manager_test'] = True
    except Exception as e:
        console.error(f"   ✗ 文件管理模块测试失败: {str(e)}")
    
    # 4. 测试文件监控模块（简化测试）
    console.print_separator()
    console.info("4. 测试文件监控模块...")
    try:
        from core.file_monitor import FileMonitor
        
        # 创建监控器实例（不启动）
        monitor = FileMonitor(
            watch_dir="test_data/monitor",
            backup_dir="test_data/backup",
            db_manager=None,
            console=console,
            enable_database=False
        )
        
        # 检查状态
        status = monitor.get_status()
        console.success(f"   ✓ 文件监控模块初始化成功")
        console.info(f"   - 监控目录存在: {status['watch_dir_exists']}")
        console.info(f"   - 备份目录存在: {status['backup_dir_exists']}")
        
        test_results['monitor_test'] = True
    except Exception as e:
        console.error(f"   ✗ 文件监控模块测试失败: {str(e)}")
    
    # 显示测试结果汇总
    console.print_separator()
    console.info("测试结果汇总:")
    
    passed_tests = sum(test_results.values())
    total_tests = len(test_results)
    
    for test_name, result in test_results.items():
        status = "✓ 通过" if result else "✗ 失败"
        color_func = console.success if result else console.error
        color_func(f"   {test_name}: {status}")
    
    console.print_separator()
    if passed_tests == total_tests:
        console.success(f"🎉 所有测试通过! ({passed_tests}/{total_tests})")
        console.success("Sync日志解析系统功能正常，可以投入使用!")
        return True
    else:
        console.warning(f"⚠️  部分测试失败 ({passed_tests}/{total_tests})")
        console.info("系统基本功能可用，但建议检查失败的模块")
        return False

if __name__ == "__main__":
    success = test_all_components()
    sys.exit(0 if success else 1)