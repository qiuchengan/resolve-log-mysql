#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sync日志解析系统主程序

一个基于Python的后台服务程序，用于实时监控和解析文件同步日志，
并将解析结果存储到MySQL数据库中。
"""

import sys
import signal
import time
import argparse
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.file_monitor import FileMonitor
from core.database import DatabaseManager
from utils.logger import setup_logger, configure_logging_from_config
from utils.console import ConsoleOutput
from config.settings import Settings


class SyncLogParserApp:
    """Sync日志解析系统应用程序"""
    
    def __init__(self, config_file: str = None):
        """初始化应用程序
        
        Args:
            config_file: 配置文件路径
        """
        self.config_file = config_file
        self.console = ConsoleOutput()
        self.logger = None
        self.settings = None
        self.db_manager = None
        self.file_monitor = None
        self._running = False
    
    def initialize(self):
        """初始化系统组件"""
        try:
            # 显示启动信息
            self.console.print_header("Sync日志解析系统")
            self.console.info("系统正在初始化...")
            
            # 加载配置
            self.settings = Settings(self.config_file)
            self.console.success("配置文件加载成功")
            
            # 设置日志
            self.logger = configure_logging_from_config(self.settings.logging_config)
            self.console.success("日志系统初始化成功")
            
            # 初始化数据库
            self.db_manager = DatabaseManager(self.settings.database_config)
            
            # 数据库连接诊断
            self._diagnose_database_connection()
            
            self.db_manager.init_database()
            self.console.success("数据库连接成功")
            
            # 初始化文件监控
            self.file_monitor = FileMonitor(
                watch_dir=self.settings.watch_directory,
                backup_dir=self.settings.backup_directory,
                db_manager=self.db_manager,
                console=self.console,
                settings=self.settings
            )
            
            self.console.success("系统初始化完成")
            self.logger.info("Sync日志解析系统初始化成功")
            
        except Exception as e:
            self.console.error(f"系统初始化失败: {str(e)}")
            if self.logger:
                self.logger.error(f"系统初始化失败: {str(e)}", exc_info=True)
            raise
    
    def start(self):
        """启动系统"""
        try:
            self.console.print_separator()
            self.console.info("启动Sync日志解析系统...")
            
            # 显示配置信息
            self._display_config_info()
            
            # 启动文件监控
            self.file_monitor.start()
            
            self._running = True
            self.console.success("Sync日志解析系统启动成功")
            self.console.info("系统正在运行中，按 Ctrl+C 停止...")
            self.logger.info("Sync日志解析系统启动成功")
            
            # 主循环
            self._main_loop()
            
        except KeyboardInterrupt:
            self.console.info("接收到停止信号...")
        except Exception as e:
            self.console.error(f"系统运行失败: {str(e)}")
            self.logger.error(f"系统运行失败: {str(e)}", exc_info=True)
            raise
        finally:
            self.stop()
    
    def stop(self):
        """停止系统"""
        if not self._running:
            return
        
        try:
            self.console.info("正在停止系统...")
            
            # 停止文件监控
            if self.file_monitor:
                self.file_monitor.stop()
            
            # 断开数据库连接
            if self.db_manager:
                self.db_manager.disconnect()
            
            self._running = False
            self.console.success("系统已安全停止")
            
            if self.logger:
                self.logger.info("Sync日志解析系统已停止")
            
        except Exception as e:
            self.console.error(f"停止系统时发生错误: {str(e)}")
            if self.logger:
                self.logger.error(f"停止系统时发生错误: {str(e)}", exc_info=True)
    
    def _display_config_info(self):
        """显示配置信息"""
        self.console.info(f"监控目录: {self.settings.watch_directory}")
        self.console.info(f"备份目录: {self.settings.backup_directory}")
        self.console.info(f"数据库: {self.settings.database_config['host']}:{self.settings.database_config['port']}/{self.settings.database_config['database']}")
        
        # 显示解析方式
        use_regex = self.settings.get_use_regex()
        if use_regex:
            self.console.info("解析方式: 正则表达式解析（兼容模式）")
        else:
            self.console.info("解析方式: 逗号分隔解析（高效模式）")
        
        # 显示时区转换配置
        convert_tz = self.settings.get_convert_tz()
        if convert_tz:
            self.console.info("时区转换: 启用（UTC转东8区）")
        else:
            self.console.info("时区转换: 禁用（保持UTC时间，提高效率）")
        
        self.console.print_separator()
    
    def _main_loop(self):
        """主循环"""
        try:
            health_check_counter = 0
            while self._running:
                time.sleep(1)
                health_check_counter += 1
                
                # 检查文件监控状态
                if not self.file_monitor.is_running():
                    self.console.warning("文件监控服务已停止，尝试重启...")
                    self.file_monitor.start()
                
                # 每60秒进行一次数据库健康检查
                if health_check_counter >= 60:
                    self._periodic_database_health_check()
                    health_check_counter = 0
                    
        except KeyboardInterrupt:
            raise
        except Exception as e:
            self.console.error(f"主循环发生错误: {str(e)}")
            self.logger.error(f"主循环发生错误: {str(e)}", exc_info=True)
    
    def _diagnose_database_connection(self):
        """诊断数据库连接"""
        try:
            self.console.info("正在诊断数据库连接...")
            
            # 测试连接
            if self.db_manager.test_connection():
                self.console.success("数据库连接诊断通过")
                
                # 显示连接池统计信息
                if hasattr(self.db_manager, 'get_connection_stats'):
                    stats = self.db_manager.get_connection_stats()
                    self.console.info(f"连接池状态: 总连接数={stats['total_connections']}, 活跃连接数={stats['active_connections']}, 空闲连接数={stats['idle_connections']}")
            else:
                self.console.error("数据库连接诊断失败")
                raise Exception("数据库连接不可用")
                
        except Exception as e:
            self.console.error(f"数据库连接诊断失败: {str(e)}")
            if self.logger:
                self.logger.error(f"数据库连接诊断失败: {str(e)}", exc_info=True)
            raise
    
    def _periodic_database_health_check(self):
        """定期数据库健康检查"""
        try:
            if not self.db_manager.test_connection():
                self.console.error("数据库连接健康检查失败，尝试重新连接...")
                self.db_manager.connect()
                if self.db_manager.test_connection():
                    self.console.success("数据库重新连接成功")
                else:
                    self.console.error("数据库重新连接失败")
        except Exception as e:
            self.console.error(f"数据库健康检查失败: {str(e)}")
            if self.logger:
                self.logger.error(f"数据库健康检查失败: {str(e)}", exc_info=True)
    
    def get_status(self) -> dict:
        """获取系统状态
        
        Returns:
            系统状态字典
        """
        status = {
            'running': self._running,
            'database_connected': self.db_manager.test_connection() if self.db_manager else False,
            'file_monitor_running': self.file_monitor.is_running() if self.file_monitor else False
        }
        
        # 添加数据库连接池统计信息
        if self.db_manager and hasattr(self.db_manager, 'get_connection_stats'):
            status['database_stats'] = self.db_manager.get_connection_stats()
        
        if self.file_monitor:
            status.update(self.file_monitor.get_status())
        
        return status


def signal_handler(signum, frame):
    """信号处理器"""
    print("\n接收到停止信号，正在关闭系统...")
    sys.exit(0)


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='Sync日志解析系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python main.py                    # 使用默认配置文件
  python main.py -c custom.ini      # 使用自定义配置文件
  python main.py --status           # 显示系统状态
  python main.py --test-db          # 测试数据库连接
        """
    )
    
    parser.add_argument(
        '-c', '--config',
        type=str,
        help='配置文件路径 (默认: config.ini)'
    )
    
    parser.add_argument(
        '--status',
        action='store_true',
        help='显示系统状态并退出'
    )
    
    parser.add_argument(
        '--test-db',
        action='store_true',
        help='测试数据库连接并退出'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='Sync日志解析系统 v1.0.0'
    )
    
    return parser.parse_args()


def test_database_connection(config_file: str = None):
    """测试数据库连接
    
    Args:
        config_file: 配置文件路径
    """
    console = ConsoleOutput()
    
    try:
        console.info("正在测试数据库连接...")
        
        settings = Settings(config_file)
        db_manager = DatabaseManager(settings.database_config)
        
        # 测试连接
        if db_manager.test_connection():
            console.success("数据库连接测试成功")
            console.info(f"数据库: {settings.database_config['host']}:{settings.database_config['port']}/{settings.database_config['database']}")
            
            # 显示连接池统计信息
            if hasattr(db_manager, 'get_connection_stats'):
                stats = db_manager.get_connection_stats()
                console.info(f"连接池状态: 总连接数={stats['total_connections']}, 活跃连接数={stats['active_connections']}, 空闲连接数={stats['idle_connections']}")
        else:
            console.error("数据库连接测试失败")
            sys.exit(1)
        
        db_manager.disconnect()
        
    except Exception as e:
        console.error(f"数据库连接测试失败: {str(e)}")
        sys.exit(1)


def main():
    """主函数"""
    # 设置信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 解析命令行参数
    args = parse_arguments()
    
    # 处理特殊命令
    if args.test_db:
        test_database_connection(args.config)
        return
    
    # 创建应用程序实例
    app = SyncLogParserApp(args.config)
    
    try:
        # 初始化系统
        app.initialize()
        
        # 处理状态查询
        if args.status:
            status = app.get_status()
            console = ConsoleOutput()
            console.print_header("系统状态")
            for key, value in status.items():
                console.info(f"{key}: {value}")
            return
        
        # 启动系统
        app.start()
        
    except Exception as e:
        console = ConsoleOutput()
        console.error(f"程序执行失败: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()