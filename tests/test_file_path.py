import os
import pytest

def test_file_storage_path():
    # 预期的文件存储路径
    expected_path = 'project_directory/storage/'
    
    # 实际实现的文件存储路径
    actual_path = os.path.join('project_directory', 'storage')
    
    # 验证路径是否正确
    assert actual_path == expected_path, f"路径错误: 预期 {expected_path}, 实际 {actual_path}"