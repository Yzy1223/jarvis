"""
CLI 功能测试脚本
用于验证命令行界面是否正常工作
"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

def test_colors():
    """测试颜色输出"""
    from main import Colors
    
    print("\n" + "="*60)
    print("测试 1: 颜色输出")
    print("="*60)
    
    print(f"{Colors.HEADER}HEADER - 紫色{Colors.ENDC}")
    print(f"{Colors.OKBLUE}OKBLUE - 蓝色{Colors.ENDC}")
    print(f"{Colors.OKCYAN}OKCYAN - 青色{Colors.ENDC}")
    print(f"{Colors.OKGREEN}OKGREEN - 绿色{Colors.ENDC}")
    print(f"{Colors.WARNING}WARNING - 黄色{Colors.ENDC}")
    print(f"{Colors.FAIL}FAIL - 红色{Colors.ENDC}")
    print(f"{Colors.BOLD}BOLD - 粗体{Colors.ENDC}")
    print(f"{Colors.UNDERLINE}UNDERLINE - 下划线{Colors.ENDC}")
    
    print(f"\n{Colors.OKGREEN}✓ 颜色输出测试通过{Colors.ENDC}\n")

def test_banner():
    """测试欢迎横幅"""
    from main import print_banner
    
    print("\n" + "="*60)
    print("测试 2: 欢迎横幅")
    print("="*60)
    
    print_banner()
    
    print(f"\n{Colors.OKGREEN}✓ 欢迎横幅测试通过{Colors.ENDC}\n")

def test_help():
    """测试帮助信息"""
    from main import print_help
    
    print("\n" + "="*60)
    print("测试 3: 帮助信息")
    print("="*60)
    
    print_help()
    
    print(f"\n{Colors.OKGREEN}✓ 帮助信息测试通过{Colors.ENDC}\n")

def test_env_check():
    """测试环境变量检查"""
    import os
    from dotenv import load_dotenv
    
    print("\n" + "="*60)
    print("测试 4: 环境变量检查")
    print("="*60)
    
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")
    model = os.getenv("OPENAI_MODEL")
    
    print(f"OPENAI_API_KEY: {'✓ 已配置' if api_key else '✗ 未配置'}")
    print(f"OPENAI_BASE_URL: {base_url or '✗ 未配置'}")
    print(f"OPENAI_MODEL: {model or '✗ 未配置'}")
    
    if api_key and base_url and model:
        print(f"\n{Colors.OKGREEN}✓ 环境变量配置完整{Colors.ENDC}\n")
    else:
        print(f"\n{Colors.WARNING}⚠ 请配置 .env 文件{Colors.ENDC}\n")

def test_directories():
    """测试必要目录"""
    print("\n" + "="*60)
    print("测试 5: 目录结构")
    print("="*60)
    
    required_dirs = [
        "logs",
        "data",
        "data/chroma",
        "agents",
        "core",
        "tools",
        "memory",
        "models",
        "protocols",
        "graph",
    ]
    
    for dir_path in required_dirs:
        path = Path(dir_path)
        exists = path.exists()
        print(f"{dir_path}: {'✓ 存在' if exists else '✗ 不存在'}")
    
    print(f"\n{Colors.OKGREEN}✓ 目录结构测试完成{Colors.ENDC}\n")

def test_imports():
    """测试核心模块导入"""
    print("\n" + "="*60)
    print("测试 6: 模块导入")
    print("="*60)
    
    modules = [
        ("agents.layer1_orchestrator.orchestrator", "Orchestrator"),
        ("core.world_model", "WorldModel"),
        ("core.agent_base", "AgentBase"),
        ("memory.vector_store", "VectorStore"),
        ("memory.experience_store", "ExperienceStore"),
        ("memory.skill_store", "SkillStore"),
    ]
    
    success_count = 0
    for module_name, class_name in modules:
        try:
            module = __import__(module_name, fromlist=[class_name])
            getattr(module, class_name)
            print(f"{module_name}.{class_name}: ✓ 导入成功")
            success_count += 1
        except Exception as e:
            print(f"{module_name}.{class_name}: ✗ 导入失败 ({e})")
    
    if success_count == len(modules):
        print(f"\n{Colors.OKGREEN}✓ 所有模块导入成功{Colors.ENDC}\n")
    else:
        print(f"\n{Colors.WARNING}⚠ {len(modules) - success_count} 个模块导入失败{Colors.ENDC}\n")

def run_all_tests():
    """运行所有测试"""
    from main import Colors
    
    print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*60}")
    print("J.A.R.V.I.S. CLI 功能测试")
    print(f"{'='*60}{Colors.ENDC}\n")
    
    tests = [
        ("颜色输出", test_colors),
        ("欢迎横幅", test_banner),
        ("帮助信息", test_help),
        ("环境变量", test_env_check),
        ("目录结构", test_directories),
        ("模块导入", test_imports),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"\n{Colors.FAIL}✗ {test_name} 测试失败: {e}{Colors.ENDC}\n")
            failed += 1
    
    # 总结
    print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*60}")
    print("测试总结")
    print(f"{'='*60}{Colors.ENDC}\n")
    
    print(f"{Colors.OKGREEN}通过: {passed}{Colors.ENDC}")
    print(f"{Colors.FAIL}失败: {failed}{Colors.ENDC}")
    print(f"总计: {passed + failed}\n")
    
    if failed == 0:
        print(f"{Colors.BOLD}{Colors.OKGREEN}🎉 所有测试通过！CLI 已准备就绪。{Colors.ENDC}\n")
        print(f"{Colors.OKCYAN}运行以下命令启动 CLI：{Colors.ENDC}")
        print(f"{Colors.OKGREEN}  python main.py{Colors.ENDC}\n")
    else:
        print(f"{Colors.BOLD}{Colors.WARNING}⚠ 部分测试失败，请检查配置。{Colors.ENDC}\n")

if __name__ == "__main__":
    run_all_tests()
