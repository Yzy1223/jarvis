# 🖥️ CLI 命令行使用指南

## 🚀 快速开始

### 1. 配置环境

```bash
# 1. 进入项目目录
cd jarvis

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key
cp .env.example .env
# 编辑 .env 文件，填入你的 API Key
```

### 2. 启动 CLI

```bash
# 简单模式（推荐新手）
python main.py

# Graph 模式（完整工作流）
python main.py graph
```

---

## 💬 基础对话

### 单行输入

```
你: 帮我写一个学生成绩管理系统
```

### 多行输入

当你需要输入长文本或多行需求时：

```
你: >>>
... 帮我写一个学生成绩管理系统
... 要求：
... 1. 前端用 React
... 2. 后端用 FastAPI
... 3. 数据库用 SQLite
... 4. 支持成绩录入和查询
... <<<
```

---

## 🎮 系统命令

| 命令 | 功能 | 示例 |
|------|------|------|
| `help` | 查看帮助信息 | `你: help` |
| `clear` | 清屏 | `你: clear` |
| `status` | 查看系统状态（经验数、技能数） | `你: status` |
| `exit` | 退出系统 | `你: exit` |

---

## 🔄 工作流程

### 完整对话示例

```
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        J.A.R.V.I.S. v2.1  - 多智能体协作系统                 ║
║                                                              ║
║  ✓ 数据不出网  ✓ 越用越聪明  ✓ 自动提炼技能                  ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

你: 帮我写一个学生成绩管理系统

J.A.R.V.I.S.: 思考中...

J.A.R.V.I.S.: 我理解了你的需求。这是一个全栈 Web 应用。

推荐技术栈：
  • 前端：React 18 + Ant Design
  • 后端：FastAPI + Pydantic
  • 数据库：SQLite（内存模式，适合演示）
  • 功能：学生信息管理、成绩录入、绩点计算、成绩查询

是否使用这个方案？（可以/调整/重新规划）

确认: 可以

J.A.R.V.I.S.: 好的，开始执行...

[执行过程...]

J.A.R.V.I.S.: 任务完成！已生成以下文件：
  • backend/main.py - FastAPI 后端
  • backend/models.py - 数据模型
  • frontend/src/App.jsx - React 前端
  • frontend/src/components/GradeForm.jsx - 成绩录入表单

你对这次执行满意吗？（满意/不满意/需要调整）

反馈: 满意

J.A.R.V.I.S.: 太好了！我已经记录了这次成功的经验。
下次遇到类似任务会更快完成。

你: exit

J.A.R.V.I.S. 已关闭。再见！
```

---

## 🎨 界面特性

### 彩色输出

- **绿色** - 用户输入提示
- **青色** - J.A.R.V.I.S. 响应
- **黄色** - 警告和提示
- **红色** - 错误信息

### 状态提示

- `你:` - 空闲状态，等待新任务
- `确认:` - 等待确认技术方案
- `反馈:` - 等待满意度反馈

### 进度提示

- `思考中...` - 正在分析需求
- `处理中...` - 正在执行任务

---

## 🛠️ 高级用法

### 1. 查看系统状态

```
你: status

═══════════════════════════════════════════════════════════════
系统状态

✓ 经验库：已存储 5 条经验
✓ 技能库：已孵化 2 个技能
✓ 向量数据库：运行正常
✓ LLM 连接：正常

═══════════════════════════════════════════════════════════════
```

### 2. 中断执行

按 `Ctrl+C` 可以随时中断当前执行：

```
你: 帮我写一个复杂的系统
J.A.R.V.I.S.: 思考中...
^C
J.A.R.V.I.S. 已关闭。再见！
```

### 3. 清屏

当对话太长时，可以清屏：

```
你: clear
```

---

## 🐛 常见问题

### Q1: 启动时报错 "未配置 OPENAI_API_KEY"

**解决方法：**
```bash
# 1. 复制示例配置
cp .env.example .env

# 2. 编辑 .env 文件
nano .env  # 或用其他编辑器

# 3. 填入你的 API Key
OPENAI_API_KEY=your-api-key-here
OPENAI_BASE_URL=https://api.openai-proxy.org/v1
OPENAI_MODEL=gpt-4o
```

### Q2: 中文显示乱码

**Windows 用户：**
```bash
# 设置控制台编码为 UTF-8
chcp 65001
python main.py
```

**或者在代码中添加：**
```python
import sys
sys.stdout.reconfigure(encoding='utf-8')
```

### Q3: 颜色不显示

某些终端不支持 ANSI 颜色代码。

**解决方法：**
- Windows: 使用 Windows Terminal 或 PowerShell 7+
- macOS/Linux: 使用现代终端（iTerm2、GNOME Terminal 等）

### Q4: 如何退出多行输入模式

输入 `<<<` 结束多行输入，或按 `Ctrl+C` 取消。

---

## 📊 两种模式对比

| 特性 | Simple 模式 | Graph 模式 |
|------|------------|-----------|
| **启动命令** | `python main.py` | `python main.py graph` |
| **适合场景** | 调试、快速测试 | 生产环境、复杂任务 |
| **工作流** | 简化流程 | 完整 LangGraph 工作流 |
| **状态管理** | 简单状态机 | 完整状态图 |
| **错误恢复** | 基础 | 高级（支持回滚） |
| **性能** | 快 | 稍慢（更完整） |

**推荐：**
- 新手学习：使用 Simple 模式
- 生产使用：使用 Graph 模式

---

## 🎯 使用技巧

### 1. 清晰描述需求

**❌ 不好的描述：**
```
你: 写个系统
```

**✅ 好的描述：**
```
你: >>>
帮我写一个学生成绩管理系统
功能需求：
1. 学生信息管理（增删改查）
2. 成绩录入（支持批量导入）
3. 绩点自动计算
4. 成绩查询和统计

技术要求：
- 前端：React + Ant Design
- 后端：FastAPI
- 数据库：SQLite
<<<
```

### 2. 及时反馈

J.A.R.V.I.S. 会根据你的反馈学习：

- **满意** → 记录成功经验，下次更快
- **不满意** → 深度反思，避免重蹈覆辙
- **需要调整** → 局部优化，不重新开始

### 3. 利用历史经验

第 4 次遇到同类任务时，J.A.R.V.I.S. 会直接调用已孵化的技能，速度提升 5 倍！

---

## 🔧 自定义配置

### 修改提示符

编辑 `main.py` 中的 `Colors` 类：

```python
class Colors:
    HEADER = '\033[95m'      # 紫色
    OKBLUE = '\033[94m'      # 蓝色
    OKCYAN = '\033[96m'      # 青色
    OKGREEN = '\033[92m'     # 绿色
    WARNING = '\033[93m'     # 黄色
    FAIL = '\033[91m'        # 红色
    ENDC = '\033[0m'         # 重置
    BOLD = '\033[1m'         # 粗体
    UNDERLINE = '\033[4m'    # 下划线
```

### 修改欢迎横幅

编辑 `print_banner()` 函数。

---

## 📚 更多资源

- [README.md](README.md) - 项目完整文档
- [CONTRIBUTING.md](CONTRIBUTING.md) - 贡献指南
- [agent.md](agent.md) - Agent 行为规范

---

## 🆘 获取帮助

- **GitHub Issues**: [提交问题](https://github.com/your-username/jarvis/issues)
- **Discussions**: [参与讨论](https://github.com/your-username/jarvis/discussions)

---

**享受与 J.A.R.V.I.S. 的对话吧！** 🚀
