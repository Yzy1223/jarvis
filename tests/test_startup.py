import pytest
import subprocess

def test_project_startup():
    """测试项目启动流程是否符合文档描述"""
    try:
        result = subprocess.run(['python', 'main.py'], capture_output=True, text=True)
        assert result.returncode == 0, f"启动失败，错误信息: {result.stderr}"
        assert "启动成功" in result.stdout, "启动信息不符合预期"
    except FileNotFoundError:
        pytest.fail("main.py 文件不存在，请检查项目结构")
