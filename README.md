# 智能音乐助手 (Music Agent)

基于 LangGraph 的智能音乐推荐与 AI 作曲助手，支持网易云音乐曲库搜索和 MiniMax 音乐生成。

## 功能特性

- **智能意图理解**：Ollama (Qwen2.5) 分析用户需求
- **音乐推荐**：基于网易云音乐 API 搜索歌曲
- **AI 作曲**：MiniMax Music-2.6 生成定制化音乐
- **双模式运行**：Web API 服务 / CLI 交互式

## 项目结构

```
music_agent/
├── main.py              # Web API 入口 (FastAPI)
├── main2.py            # CLI 交互式入口
├── config/
│   └── setting.py      # 配置文件
├── agent/
│   ├── state.py        # LangGraph 状态定义
│   └── node.py         # Agent 节点逻辑
├── skills/
│   ├── music_retrieval/    # 网易云音乐搜索
│   ├── genre_analysis/     # 曲风分析
│   └── ai_composition/     # MiniMax AI 作曲
├── knowledge/
│   ├── neo4j_client.py    # 图数据库
│   └── vector_store.py    # 向量存储
├── search_prompts.py      # 提示词管理
└── composition/          # AI 作曲输出目录
```

## 环境要求

- Python 3.10+
- Ollama (本地 LLM)
- 网易云音乐账号
- MiniMax API Key

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件：

```env
# Ollama (LLM)
LLM_API_BASE=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=qwen2.5:7b

# MiniMax (AI 作曲)
MINIMAX_API_KEY=your_minimax_api_key
MINIMAX_API_BASE=https://api.minimaxi.com/v1
MINIMAX_MODEL=music-2.6

# 网易云音乐 (可选，需要 pyncm 登录)
# NCM_COOKIE=your_cookie
```

### 3. 启动 Ollama

```bash
ollama serve
ollama pull qwen2.5:7b
```

### 4. 运行

**Web API 模式**：
```bash
python main.py
# 访问 http://localhost:8000/docs 查看 API 文档
```

**CLI 交互模式**：
```bash
python main2.py
```

## API 接口

### POST /chat

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "播放一首苏打绿的抒情慢歌"}'
```

响应示例：
```json
{
  "answer": "为您找到以下歌曲...",
  "music_list": [...],
  "composition_result": {...}
}
```

## 工作流程

```
用户输入 → [意图理解 (Ollama)]
              ↓
         [音乐推荐 (网易云API)]
              ↓
         [曲风分析 (LLM)]
              ↓
         [AI作曲 (MiniMax)]
              ↓
         [结果汇总 (LLM)]
              ↓
           返回结果
```

## 许可证

MIT