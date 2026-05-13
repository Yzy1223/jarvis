# 贡献指南

感谢你考虑为 J.A.R.V.I.S. 做出贡献！🎉

---

## 🚀 快速开始

### 1. Fork 并克隆项目

```bash
# Fork 项目到你的 GitHub 账号
# 然后克隆到本地
git clone https://github.com/your-username/jarvis.git
cd jarvis
```

### 2. 安装开发环境

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置 API Key
cp .env.example .env
# 编辑 .env 文件，填入你的 API Key
```

### 3. 运行测试

```bash
# 运行所有测试
python -m pytest tests/ -v

# 运行特定测试
python -m pytest tests/test_orchestrator.py -v
```

---

## 📝 贡献类型

### 🐛 Bug 修复

1. 在 [Issues](https://github.com/your-username/jarvis/issues) 中搜索是否已有相关问题
2. 如果没有，创建新 Issue 描述 Bug
3. Fork 项目并创建分支：`git checkout -b fix/issue-123`
4. 修复 Bug 并添加测试用例
5. 提交 PR，关联 Issue

**Bug 报告模板：**
```markdown
**描述**
简要描述 Bug

**复现步骤**
1. 执行命令 `python main.py`
2. 输入 "..."
3. 看到错误 "..."

**期望行为**
应该显示 "..."

**实际行为**
显示了 "..."

**环境信息**
- OS: Windows 11 / macOS 14 / Ubuntu 22.04
- Python 版本: 3.10.5
- J.A.R.V.I.S. 版本: v2.1.0
```

### ✨ 新增功能

1. 先在 [Discussions](https://github.com/your-username/jarvis/discussions) 讨论你的想法
2. 获得维护者同意后，创建 Issue
3. Fork 项目并创建分支：`git checkout -b feature/new-worker`
4. 实现功能并添加测试
5. 更新文档（README.md、CHANGELOG.md）
6. 提交 PR

### 📚 文档改进

- 修正拼写错误
- 改进说明清晰度
- 添加使用示例
- 翻译文档

直接提交 PR 即可，无需创建 Issue。

---

## 🏗️ 代码规范

### Python 代码风格

遵循 [PEP 8](https://pep8.org/) 规范：

```python
# ✅ 好的示例
class FrontendAgent(WorkerBase):
    """前端开发 Agent
    
    负责生成 React/Vue 前端代码。
    """
    
    def __init__(self, llm, tools):
        super().__init__(name="frontend_agent", llm=llm, tools=tools)
    
    def execute(self, task: Task) -> dict:
        """执行前端开发任务"""
        result = self._generate_code(task)
        return {"status": "success", "output": result}

# ❌ 不好的示例
class frontend_agent:  # 类名应该用 PascalCase
    def execute(self,task):  # 缺少类型注解和文档字符串
        result=self._generate_code(task)  # 缺少空格
        return result
```

### 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| 类名 | PascalCase | `FrontendAgent`, `WorldModel` |
| 函数/方法 | snake_case | `execute_task()`, `get_experience()` |
| 常量 | UPPER_SNAKE_CASE | `MAX_RETRIES`, `DEFAULT_MODEL` |
| 私有方法 | _snake_case | `_pre_action_check()` |

### 文档字符串

所有公共类和方法必须有文档字符串：

```python
def extract_experience(self, conversation_history: list) -> Experience:
    """从对话历史中提取经验
    
    Args:
        conversation_history: 完整的对话历史记录
        
    Returns:
        Experience: 提炼后的经验对象
        
    Raises:
        ValueError: 如果对话历史为空
    """
    pass
```

---

## 🧪 测试要求

### 必须添加测试的情况

- 新增功能
- Bug 修复
- 修改核心逻辑（core/、agents/、protocols/）

### 测试文件结构

```
tests/
├── test_orchestrator.py      # Orchestrator 测试
├── test_workers.py            # Workers 测试
├── test_inspector.py          # Inspector 测试
├── test_cortex.py             # Cortex 测试
└── test_tools.py              # Tools 测试
```

### 测试示例

```python
import pytest
from agents.layer1_orchestrator.orchestrator import Orchestrator

def test_orchestrator_intent_recognition():
    """测试意图识别功能"""
    orchestrator = Orchestrator()
    
    # 测试全栈 Web 任务识别
    intent = orchestrator.recognize_intent("写一个学生管理系统")
    assert intent == "fullstack_web"
    
    # 测试 Bug 修复任务识别
    intent = orchestrator.recognize_intent("修复登录失败的问题")
    assert intent == "bugfix"
```

---

## 📦 提交规范

### Commit Message 格式

使用 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/) 规范：

```
<类型>(<范围>): <描述>

[可选的正文]

[可选的脚注]
```

**类型：**
- `feat`: 新增功能
- `fix`: Bug 修复
- `docs`: 文档修改
- `style`: 代码格式（不影响功能）
- `refactor`: 重构（不是新增功能，也不是修复 Bug）
- `test`: 添加测试
- `chore`: 构建过程或辅助工具的变动

**示例：**
```bash
feat(workers): 添加 DevOps Agent

- 支持 Docker 容器管理
- 支持 Kubernetes 部署
- 添加相关测试用例

Closes #42
```

```bash
fix(inspector): 修复 A2A 消息格式校验错误

当 payload 为空时会抛出 KeyError

Fixes #38
```

---

## 🔀 Pull Request 流程

### 1. 创建分支

```bash
# 从 main 分支创建新分支
git checkout main
git pull origin main
git checkout -b feature/your-feature-name
```

### 2. 开发并提交

```bash
# 添加修改
git add .

# 提交（遵循 Commit Message 规范）
git commit -m "feat(workers): 添加 DevOps Agent"

# 推送到你的 Fork
git push origin feature/your-feature-name
```

### 3. 创建 Pull Request

1. 访问你的 Fork 页面
2. 点击 "Compare & pull request"
3. 填写 PR 描述（使用下面的模板）
4. 等待 Code Review

**PR 描述模板：**
```markdown
## 变更类型
- [ ] Bug 修复
- [ ] 新增功能
- [ ] 文档改进
- [ ] 代码重构
- [ ] 性能优化

## 变更描述
简要描述你的修改

## 关联 Issue
Closes #123

## 测试
- [ ] 添加了新的测试用例
- [ ] 所有测试通过
- [ ] 手动测试通过

## 检查清单
- [ ] 代码遵循项目规范
- [ ] 添加了必要的文档字符串
- [ ] 更新了 CHANGELOG.md
- [ ] 更新了 README.md（如果需要）
```

### 4. Code Review

- 维护者会审查你的代码
- 根据反馈修改代码
- 所有检查通过后会被合并

---

## 🎯 最欢迎的贡献

### 高优先级

| 类型 | 说明 | 难度 |
|------|------|------|
| **新增 Worker** | DevOps Agent、Security Agent、Mobile Agent | ⭐⭐⭐ |
| **Bug 修复** | 修复已知问题 | ⭐⭐ |
| **性能优化** | 向量检索速度、LLM 调用优化 | ⭐⭐⭐⭐ |
| **文档完善** | 使用教程、API 文档 | ⭐ |

### 中优先级

- 添加更多测试用例
- 改进错误处理
- 优化日志输出
- 添加配置选项

### 低优先级

- 代码格式优化
- 注释改进
- 拼写错误修正

---

## 🏆 贡献者名单

感谢所有贡献者！你的名字会出现在这里。

<!-- 贡献者列表会自动生成 -->

---

## 📮 联系方式

- **Issues**: [GitHub Issues](https://github.com/your-username/jarvis/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-username/jarvis/discussions)
- **Email**: your-email@example.com

---

## 📄 许可证

通过贡献代码，你同意你的贡献将在 [Apache 2.0](LICENSE) 许可证下发布。
