#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
from core.log_parser import LogParser
from core.database import DatabaseManager
from config.settings import Settings

def test_log_parser():
    """测试日志解析器功能"""
    print("=" * 50)
    print("           日志解析器测试")
    print("=" * 50)
    
    # 初始化配置
    settings = Settings()
    
    # 初始化解析器
    parser = LogParser()
    
    # 初始化数据库
    db = DatabaseManager(settings.database_config)
    db.connect()
    
    # 获取日志文件
    log_dir = '/pro/resolve_log_mysql/logfiles'
    files = [f for f in os.listdir(log_dir) if f.startswith('sync_')]
    print(f"找到 {len(files)} 个日志文件")
    
    if not files:
        print("没有找到日志文件")
        return
    
    # 测试解析前两个文件
    for i, filename in enumerate(files[:2]):
        print(f"\n--- 测试文件 {i+1}: {filename} ---")
        file_path = os.path.join(log_dir, filename)
        
        try:
            result = parser.parse_file(file_path)
            if result and 'file_info' in result:
                file_info = result['file_info']
                log_entries = result['log_entries']
                print(f"文件信息解析成功:")
                print(f"  - 文件名: {file_info.get('filename')}")
                print(f"  - 文件大小: {file_info.get('file_size')}")
                print(f"  - 日志条目数: {file_info.get('line_count')}")
                print(f"  - 开始时间: {file_info.get('start_at')}")
                print(f"  - 结束时间: {file_info.get('end_at')}")
                print(f"  - 成功数量: {file_info.get('succeed_count')}")
                print(f"  - 成功字节: {file_info.get('succeed_bytes')}")
                print(f"  - 失败数量: {file_info.get('failed_count')}")
                print(f"  - 耗时: {file_info.get('cost')}")
                print(f"  - 解析到的日志条目: {len(log_entries)} 条")
                
                if log_entries:
                    print(f"  - 第一条日志示例: {log_entries[0]}")
                    
                if 'error' in result:
                    print(f"  - 解析错误: {result['error']}")
            else:
                print("文件解析失败")
        except Exception as e:
            print(f"解析文件时出错: {str(e)}")
    
    # 关闭数据库连接
    if hasattr(db, 'connection') and db.connection:
        db.connection.close()
    print("\n测试完成")

if __name__ == "__main__":
    test_log_parser()