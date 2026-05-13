# 🚀 从这里开始！

## ✅ 依赖已安装完成

所有 Python 依赖包已经成功安装！

---

## 📝 下一步：配置 API Key

### 方式一：使用自动检查脚本（推荐）⭐

**双击运行：`check_and_start.bat`**

这个脚本会：
1. ✅ 自动检查 API Key 是否配置
2. ✅ 如果未配置，自动打开 .env 文件让你编辑
3. ✅ 配置完成后自动启动 CLI

---

### 方式二：手动配置

1. **打开 `.env` 文件**
   - 双击 `.env` 文件
   - 或用记事本打开

2. **填入你的 API Key**
   ```
   # 修改前
   OPENAI_API_KEY=your-api-key-here
   
   # 修改后（填入你的真实 Key）
   OPENAI_API_KEY=sk-你的真实APIKey
   ```

3. **保存文件**

4. **启动 CLI**
   - 双击 `start.bat`
   - 或在终端运行：`python main.py`

---

## 🎮 启动方式

### 🥇 最简单：双击 `check_and_start.bat`

会自动检查配置并启动。

### 🥈 备选：双击 `start.bat`

直接启动（需要先手动配置 API Key）。

### 🥉 命令行：

```cmd
# 在 jarvis 目录下
python main.py
```

---

## 💬 使用示例

启动后你会看到：

```
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        J.A.R.V.I.S. v2.1  - 多智能体协作系统                 ║
║                                                              ║
║  ✓ 数据不出网  ✓ 越用越聪明  ✓ 自动提炼技能                  ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

你: 帮我写一个 TODO 应用
```

---

## 🆘 遇到问题？

### 问题 1：API Key 在哪里获取？

根据你使用的服务：

- **OpenAI 官方**: https://platform.openai.com/api-keys
- **OpenAI 代理**: 你的代理服务商提供
- **DeepSeek**: https://platform.deepseek.com/api_keys
- **硅基流动**: https://cloud.siliconflow.cn/account/ak

### 问题 2：启动后报错？

运行诊断脚本：
```cmd
diagnose.bat
```

### 问题 3：需要更多帮助？

查看详细文档：
- `CLI_USAGE.md` - 使用指南
- `WINDOWS_START_GUIDE.md` - Windows 启动指南

---

## 🎯 快速开始（3 步）

```
1. 双击 check_and_start.bat
2. 填入 API Key（如果提示）
3. 开始对话！
```

**就这么简单！** 🚀
