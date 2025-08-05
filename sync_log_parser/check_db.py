#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from core.database import DatabaseManager
from config.settings import Settings

def check_database():
    """检查数据库中的数据"""
    print("=" * 50)
    print("           数据库数据检查")
    print("=" * 50)
    
    settings = Settings()
    db = DatabaseManager(settings.database_config)
    db.connect()
    
    cursor = db.connection.cursor()
    
    # 检查files表
    cursor.execute('SELECT COUNT(*) FROM files')
    files_count = cursor.fetchone()[0]
    print(f'files表记录数: {files_count}')
    
    # 检查contents表
    cursor.execute('SELECT COUNT(*) FROM contents')
    contents_count = cursor.fetchone()[0]
    print(f'contents表记录数: {contents_count}')
    
    # 显示最近的文件记录
    cursor.execute('''
        SELECT filename, line_count, succeed_count, failed_count, 
               start_at, end_at, succeed_bytes, cost 
        FROM files 
        ORDER BY import_time DESC 
        LIMIT 5
    ''')
    
    print('\n最近的文件记录:')
    for row in cursor.fetchall():
        filename, line_count, succeed_count, failed_count, start_at, end_at, succeed_bytes, cost = row
        print(f'  文件: {filename}')
        print(f'    日志条目数: {line_count}')
        print(f'    成功数量: {succeed_count}')
        print(f'    失败数量: {failed_count}')
        print(f'    开始时间: {start_at}')
        print(f'    结束时间: {end_at}')
        print(f'    成功字节: {succeed_bytes}')
        print(f'    耗时: {cost}')
        print()
    
    # 显示部分日志内容
    cursor.execute('''
        SELECT log_timestamp, src, dst, log_type, status_code, error_message
        FROM contents 
        ORDER BY log_timestamp DESC 
        LIMIT 5
    ''')
    
    print('最近的日志内容:')
    for row in cursor.fetchall():
        log_timestamp, src, dst, log_type, status_code, error_message = row
        print(f'  时间: {log_timestamp}')
        print(f'  类型: {log_type}')
        print(f'  源: {src}')
        print(f'  目标: {dst}')
        print(f'  状态: {status_code}')
        if error_message:
            print(f'  错误: {error_message}')
        print()
    
    cursor.close()
    db.connection.close()
    print("检查完成")

if __name__ == "__main__":
    check_database()