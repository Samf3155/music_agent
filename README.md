# 🎵 智能音乐助手 (Music Agent)

基于 LangGraph 的多 Agent 协作系统，实现自然语言驱动的音乐检索、曲风分析与 AI 定制作曲全流程闭环。

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.0+-green.svg)](https://github.com/langchain-ai/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-teal.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## ✨ 功能特性

- **8 意图智能路由**：LLM 驱动，自动识别用户是想搜歌、听新歌、热门推荐、AI 作曲还是闲聊
- **多轮对话**：支持"换一批""再来几首类似的""只要慢歌"等上下文指令，记住你们聊过什么
- **网易云音乐搜索**：基于 pyncm API，支持歌手/歌名/风格搜索，含热门歌单与新歌推荐
- **AI 定制作曲**：基于 MiniMax Music-2.6，根据曲风特征生成定制化音乐
- **双入口运行**：CLI 交互式终端 + FastAPI Web 服务，开发调试与生产部署两不误
- **MCP 工具协议**：自研三层延迟加载，启动仅占几百字节，按需加载重资源

## 🏗️ 系统架构

```
用户输入："推荐周杰伦的热门歌"
     │
     ▼
┌──────────────┐
│  ① 意图识别   │  LLM 判断 → hot_songs
└──────┬───────┘
       │
       ├── 闲聊 ──────────────────────────┐
       ├── 搜歌/新歌/热门 ──→ ② 音乐检索   │
       └── 作曲 ──→ ② 检索 → ③ 曲风分析 → ④ AI 作曲
                                           │
       ┌───────────────────────────────────┘
       ▼
┌──────────────┐
│  ⑤ 结果汇总   │  LLM 整理成自然语言回答
└──────────────┘
```

## 📋 环境要求

| 依赖 | 说明 | 必需？ |
|------|------|--------|
| Python 3.10+ | 运行环境 | ✅ 必需 |
| LLM API Key | 大模型接口（兼容 OpenAI 协议） | ✅ 必需 |
| MiniMax API Key | AI 作曲引擎 | ⚠️ 仅作曲功能需要 |
| 网易云音乐账号 | 音乐搜索 API | ⚠️ 仅推荐功能需要 |

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/你的用户名/music_agent.git
cd music_agent
```

### 2. 创建虚拟环境

```bash
# Windows
python -m venv music
music\Scripts\activate

# macOS / Linux
python3 -m venv music
source music/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

```bash
# 复制配置模板
cp .env.example .env
```

编辑 `.env` 文件，填入你的 API Key：

```env
# LLM API（必需，兼容 OpenAI 协议的接口均可）
LLM_API_BASE=https://api.minimax.chat/v1
LLM_API_KEY=你的LLM_API_KEY
LLM_MODEL=MiniMax-Text-01

# MiniMax AI 作曲（可选，仅作曲功能需要）
MINIMAX_API_KEY=你的MINIMAX_API_KEY
MINIMAX_API_BASE=https://api.minimaxi.com/v1/music_generation
MINIMAX_MODEL=music-2.6
```

> **💡 提示**：LLM 接口不限于 MiniMax，任何兼容 OpenAI 协议的 API 均可使用，如 Ollama 本地模型、DeepSeek、通义千问等。只需修改 `LLM_API_BASE` 和 `LLM_MODEL` 即可。

### 5. 运行

**CLI 交互模式**（推荐首次体验）：

```bash
python main2.py
```

```
╔══════════════════════════════════════════════════╗
║          🎵 智能音乐助手 CLI 🎵                  ║
║  输入问题开始对话，例如：                         ║
║    · 推荐几首周杰伦的歌                          ║
║    · 换一批                                      ║
║    · 再来几首类似的                              ║
║    · 写一首流行风格的曲子                        ║
║  输入 /reset  清空对话历史                       ║
║  输入 exit / quit / q 退出                       ║
╚══════════════════════════════════════════════════╝
```

**Web API 模式**：

```bash
python main.py
# 访问 http://localhost:8000/docs 查看 Swagger API 文档
```

## 📡 API 接口

### POST /chat — 对话接口

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "推荐几首周杰伦的歌"}'
```

响应示例：

```json
{
  "answer": "您好~ 为您找到了周杰伦的热门歌曲...",
  "music_list": [
    {"name": "晴天", "artist": "周杰伦"},
    {"name": "七里香", "artist": "周杰伦"}
  ],
  "composition_result": null,
  "state_version": 3
}
```

**多轮对话**（传入 session_id 自动维护上下文）：

```bash
# 第一轮
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "推荐几首周杰伦的歌", "session_id": "user001"}'

# 第二轮：换一批
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "换一批", "session_id": "user001"}'
```

### POST /reset — 清空会话

```bash
curl -X POST "http://localhost:8000/reset?session_id=user001"
```

### GET /tools — 查看可用工具

```bash
curl http://localhost:8000/tools
```

## 📁 项目结构

```
music_agent/
├── main.py                  # Web API 入口 (FastAPI)
├── main2.py                 # CLI 交互式入口
├── requirements.txt         # 依赖列表
├── .env.example             # 环境变量模板
├── Dockerfile               # Docker 部署配置
├── search_prompts.py        # 集中式 Prompt 管理
│
├── app/
│   └── graph.py             # LangGraph 图编排 + MusicSession 多轮会话
│
├── agent/
│   ├── state_v2.py          # 状态定义：三业务分片 + 版本管控 Reducer
│   └── node.py              # 5 个节点：意图→检索→分析→作曲→汇总
│
├── mcp/                     # 自研 MCP 工具协议
│   ├── protocol.py          # 工具基类 + 注册中心（三层缓存）
│   ├── registry.py          # @register_tool 装饰器
│   ├── lazy_loader.py       # 三层延迟加载器
│   ├── client.py            # MCPClient 单例
│   └── tools/               # 5 个工具实现
│       ├── music_search.py
│       ├── hot_playlist.py
│       ├── new_songs.py
│       ├── genre_analysis.py
│       └── composition.py
│
├── skills/                  # Skill 业务逻辑
│   ├── music_retrieval/     # 音乐检索（pyncm API）
│   ├── genre_analysis/      # 曲风分析
│   └── ai_composition/      # AI 作曲（MiniMax API）
│
└── config/
    └── setting.py           # 配置管理（.env 加载）
```

## 🔧 常见问题

### LLM 用哪个模型？

推荐 MiniMax-Text-01，也可用任意兼容 OpenAI 协议的模型。修改 `.env` 中的 `LLM_API_BASE`、`LLM_API_KEY`、`LLM_MODEL` 即可切换。

### 网易云音乐搜索需要登录吗？

部分接口需要登录。在 `.env` 中设置 `NCM_COOKIE` 可跳过登录，获取方式：浏览器打开网易云音乐网页版，登录后从开发者工具复制 Cookie。

### 为什么 AI 作曲功能报错？

检查 `.env` 中的 `MINIMAX_API_KEY` 是否正确。没有配置的话，搜歌功能不受影响，只有作曲会报错。

### 如何切换到本地模型（Ollama）？

```env
LLM_API_BASE=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=qwen2:7b
```

### 虚拟环境目录名为什么是 `music/`？

Windows 系统下 `venv` 可能与某些工具冲突，故使用 `music/`。`.gitignore` 已将其排除。

## 📄 许可证

MIT License