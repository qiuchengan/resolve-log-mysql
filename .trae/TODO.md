# TODO:

- [x] fix_insert_file_record: 修复database.py中insert_file_record方法，当遇到重复键错误时查询并返回已存在记录的ID (priority: High)
- [x] add_duplicate_check: 修改file_monitor.py中的文件处理逻辑，在处理前先检查文件是否已存在于数据库 (priority: High)
- [x] optimize_duplicate_handling: 优化重复文件的处理流程，已存在的文件直接移动到备份目录并显示正确提示 (priority: Medium)
- [x] fix_error_messages: 确保错误信息准确反映实际情况，避免误导性提示 (priority: Medium)
- [x] test_duplicate_logic: 测试修复后的重复文件处理逻辑 (priority: Low)
