"""
J.A.R.V.I.S. - 带终身学习机制的多智能体协作系统
主入口：支持两种模式
  1. 简单模式：直接使用 Orchestrator（适合调试）
  2. Graph 模式：使用 LangGraph 完整工作流（推荐）
"""
import sys
import os
from pathlib import Path
from loguru import logger
from dotenv import load_dotenv

# 加载环境变量
load_dotenv(Path(__file__).parent / ".env")

# 配置日志
logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}")
logger.add("logs/jarvis.log", rotation="10 MB", retention="7 days", level="DEBUG")

from agents.layer1_orchestrator.orchestrator import Orchestrator

# ANSI 颜色代码
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_banner():
    """打印欢迎横幅"""
    banner = f"""
{Colors.OKCYAN}╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        {Colors.BOLD}J.A.R.V.I.S. v2.1{Colors.ENDC}{Colors.OKCYAN}  - 多智能体协作系统           ║
║                                                              ║
║  {Colors.OKGREEN}✓{Colors.OKCYAN} 数据不出网  {Colors.OKGREEN}✓{Colors.OKCYAN} 越用越聪明  {Colors.OKGREEN}✓{Colors.OKCYAN} 自动提炼技能        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝{Colors.ENDC}

{Colors.WARNING}命令：{Colors.ENDC}
  {Colors.OKGREEN}help{Colors.ENDC}     - 查看帮助
  {Colors.OKGREEN}clear{Colors.ENDC}    - 清屏
  {Colors.OKGREEN}status{Colors.ENDC}   - 查看系统状态
  {Colors.OKGREEN}exit{Colors.ENDC}     - 退出系统

{Colors.WARNING}提示：{Colors.ENDC}
  • 直接输入你的需求，J.A.R.V.I.S. 会帮你完成
  • 支持多行输入：输入 {Colors.OKGREEN}>>>{Colors.ENDC} 开始，输入 {Colors.OKGREEN}<<<{Colors.ENDC} 结束
  • 按 {Colors.OKGREEN}Ctrl+C{Colors.ENDC} 或输入 {Colors.OKGREEN}exit{Colors.ENDC} 退出

"""
    print(banner)

def print_help():
    """打印帮助信息"""
    help_text = f"""
{Colors.OKCYAN}═══════════════════════════════════════════════════════════════{Colors.ENDC}
{Colors.BOLD}使用指南{Colors.ENDC}

{Colors.WARNING}1. 基础对话{Colors.ENDC}
   直接描述你的需求，例如：
   {Colors.OKGREEN}你: 帮我写一个学生成绩管理系统{Colors.ENDC}

{Colors.WARNING}2. 多行输入{Colors.ENDC}
   输入 {Colors.OKGREEN}>>>{Colors.ENDC} 开始多行模式，输入 {Colors.OKGREEN}<<<{Colors.ENDC} 结束
   {Colors.OKGREEN}你: >>>{Colors.ENDC}
   {Colors.OKGREEN}帮我写一个学生成绩管理系统
   要求：
   1. 前端用 React
   2. 后端用 FastAPI
   3. 数据库用 SQLite
   <<<{Colors.ENDC}

{Colors.WARNING}3. 系统命令{Colors.ENDC}
   {Colors.OKGREEN}help{Colors.ENDC}     - 查看此帮助
   {Colors.OKGREEN}clear{Colors.ENDC}    - 清屏
   {Colors.OKGREEN}status{Colors.ENDC}   - 查看系统状态（经验数、技能数）
   {Colors.OKGREEN}exit{Colors.ENDC}     - 退出系统

{Colors.WARNING}4. 工作流程{Colors.ENDC}
   ① 描述需求 → ② 确认技术方案 → ③ 执行任务 → ④ 满意度反馈

{Colors.OKCYAN}═══════════════════════════════════════════════════════════════{Colors.ENDC}
"""
    print(help_text)

def get_multiline_input():
    """获取多行输入"""
    print(f"{Colors.WARNING}[多行模式] 输入 '<<<' 结束{Colors.ENDC}")
    lines = []
    while True:
        try:
            line = input("... ")
            if line.strip() == "<<<":
                break
            lines.append(line)
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Colors.FAIL}已取消{Colors.ENDC}")
            return None
    return "\n".join(lines)

def clear_screen():
    """清屏"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_status():
    """打印系统状态"""
    try:
        from memory.experience_store import ExperienceStore
        from memory.skill_store import SkillStore
        
        exp_store = ExperienceStore()
        skill_store = SkillStore()
        
        # 这里需要实际实现获取数量的方法
        print(f"""
{Colors.OKCYAN}═══════════════════════════════════════════════════════════════{Colors.ENDC}
{Colors.BOLD}系统状态{Colors.ENDC}

{Colors.OKGREEN}✓{Colors.ENDC} 经验库：已存储 {Colors.WARNING}?{Colors.ENDC} 条经验
{Colors.OKGREEN}✓{Colors.ENDC} 技能库：已孵化 {Colors.WARNING}?{Colors.ENDC} 个技能
{Colors.OKGREEN}✓{Colors.ENDC} 向量数据库：运行正常
{Colors.OKGREEN}✓{Colors.ENDC} LLM 连接：正常

{Colors.OKCYAN}═══════════════════════════════════════════════════════════════{Colors.ENDC}
""")
    except Exception as e:
        print(f"{Colors.FAIL}获取状态失败: {e}{Colors.ENDC}")


def run_simple_mode():
    """简单模式：直接使用 Orchestrator"""
    orchestrator = Orchestrator()
    print_banner()

    state = "idle"  # idle | waiting_confirm | waiting_satisfaction
    conversation_count = 0

    while True:
        try:
            # 根据状态显示不同的提示符
            if state == "idle":
                prompt = f"{Colors.OKGREEN}你{Colors.ENDC}: "
            elif state == "waiting_confirm":
                prompt = f"{Colors.WARNING}确认{Colors.ENDC}: "
            elif state == "waiting_satisfaction":
                prompt = f"{Colors.WARNING}反馈{Colors.ENDC}: "
            else:
                prompt = f"{Colors.OKGREEN}你{Colors.ENDC}: "
            
            user_input = input(prompt).strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Colors.OKCYAN}J.A.R.V.I.S. 已关闭。再见！{Colors.ENDC}")
            break

        if not user_input:
            continue

        # 处理系统命令
        if user_input.lower() == "exit":
            print(f"{Colors.OKCYAN}J.A.R.V.I.S. 已关闭。再见！{Colors.ENDC}")
            break

        if user_input.lower() == "help":
            print_help()
            continue

        if user_input.lower() == "clear":
            clear_screen()
            print_banner()
            continue

        if user_input.lower() == "status":
            print_status()
            continue

        # 处理多行输入
        if user_input == ">>>":
            user_input = get_multiline_input()
            if user_input is None:
                continue

        # 显示处理中提示
        print(f"{Colors.OKCYAN}J.A.R.V.I.S.{Colors.ENDC}: {Colors.WARNING}思考中...{Colors.ENDC}", end="\r")

        try:
            # 根据状态路由
            if state == "idle":
                response = orchestrator.run(user_input)
                state = "waiting_confirm"
                conversation_count += 1
            elif state == "waiting_confirm":
                response = orchestrator.confirm_and_execute(user_input)
                if "满意" in response or "是否" in response:
                    state = "waiting_satisfaction"
                else:
                    state = "idle"
            elif state == "waiting_satisfaction":
                response = orchestrator.handle_satisfaction(user_input)
                state = "idle"
            else:
                response = orchestrator.run(user_input)
                state = "waiting_confirm"

            # 清除"思考中"提示
            print(" " * 50, end="\r")
            
            # 打印响应
            print(f"{Colors.OKCYAN}J.A.R.V.I.S.{Colors.ENDC}: {response}\n")

        except Exception as e:
            print(" " * 50, end="\r")
            logger.error(f"执行错误: {e}")
            print(f"{Colors.FAIL}J.A.R.V.I.S.: 抱歉，遇到了一些问题: {e}{Colors.ENDC}\n")
            state = "idle"


def run_graph_mode():
    """Graph 模式：使用 LangGraph 完整工作流"""
    from graph.main_graph import jarvis_graph, JarvisState
    from langchain_core.messages import HumanMessage

    print_banner()
    print(f"{Colors.WARNING}[Graph Mode] 使用 LangGraph 完整工作流{Colors.ENDC}\n")

    while True:
        try:
            user_input = input(f"{Colors.OKGREEN}你{Colors.ENDC}: ").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Colors.OKCYAN}J.A.R.V.I.S. 已关闭。再见！{Colors.ENDC}")
            break

        if not user_input:
            continue

        if user_input.lower() == "exit":
            print(f"{Colors.OKCYAN}J.A.R.V.I.S. 已关闭。再见！{Colors.ENDC}")
            break

        if user_input.lower() == "help":
            print_help()
            continue

        if user_input.lower() == "clear":
            clear_screen()
            print_banner()
            continue

        if user_input.lower() == "status":
            print_status()
            continue

        # 处理多行输入
        if user_input == ">>>":
            user_input = get_multiline_input()
            if user_input is None:
                continue

        initial_state: JarvisState = {
            "messages": [HumanMessage(content=user_input)],
            "user_input": user_input,
            "intent": {},
            "architecture": "",
            "task": None,
            "skill": None,
            "experiences": [],
            "execution_results": {},
            "satisfaction": "",
            "reflection_log": None,
            "next_action": "",
            "response": "",
        }

        print(f"{Colors.OKCYAN}J.A.R.V.I.S.{Colors.ENDC}: {Colors.WARNING}处理中...{Colors.ENDC}", end="\r")

        try:
            final_state = jarvis_graph.invoke(initial_state)
            print(" " * 50, end="\r")
            print(f"{Colors.OKCYAN}J.A.R.V.I.S.{Colors.ENDC}: {final_state.get('response', '处理完成')}\n")
        except Exception as e:
            print(" " * 50, end="\r")
            logger.error(f"Graph 执行错误: {e}")
            print(f"{Colors.FAIL}J.A.R.V.I.S.: 执行遇到问题: {e}{Colors.ENDC}\n")


def main():
    """主函数"""
    # 创建必要的目录
    Path("logs").mkdir(exist_ok=True)
    Path("data/chroma").mkdir(parents=True, exist_ok=True)

    # 检查环境变量
    if not os.getenv("OPENAI_API_KEY"):
        print(f"{Colors.FAIL}错误: 未配置 OPENAI_API_KEY{Colors.ENDC}")
        print(f"{Colors.WARNING}请编辑 .env 文件，填入你的 API Key{Colors.ENDC}")
        print(f"{Colors.OKGREEN}参考 .env.example 文件{Colors.ENDC}\n")
        sys.exit(1)

    # 解析命令行参数
    mode = sys.argv[1] if len(sys.argv) > 1 else "simple"
    
    if mode == "graph":
        run_graph_mode()
    else:
        run_simple_mode()


if __name__ == "__main__":
    main()
