# main.py - Web API 入口 (FastAPI，支持多轮对话)
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, List, Dict
from app.graph import graph_app, create_initial_state

# 初始化 FastAPI
app = FastAPI(title="智能音乐助手API V2")


# ============================================================
# 会话管理（简单内存存储，生产环境需换 Redis/DB）
# ============================================================
_session_store: Dict[str, List[Dict[str, str]]] = {}


def get_or_create_history(session_id: str) -> List[Dict[str, str]]:
    if session_id not in _session_store:
        _session_store[session_id] = []
    return _session_store[session_id]


# ============================================================
# API 接口
# ============================================================

class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None       # 多轮会话 ID
    chat_history: Optional[List[Dict[str, str]]] = None  # 历史对话


class ChatResponse(BaseModel):
    answer: str
    music_list: Optional[list] = None
    composition_result: Optional[dict] = None
    state_version: int = 0


@app.post("/chat", summary="智能音乐助手对话接口（支持多轮）")
def chat(req: ChatRequest) -> ChatResponse:
    """
    对话接口，支持多轮对话。

    多轮方式：
    - 传入 session_id，服务端自动维护会话历史
    - 或直接传入 chat_history
    """
    # 获取历史
    if req.session_id:
        history = get_or_create_history(req.session_id)
    else:
        history = req.chat_history or []

    # 执行对话
    inputs = create_initial_state(req.query, chat_history=history)
    result = graph_app.invoke(inputs)

    # 提取结果
    messages = result.get('messages', [])
    answer = messages[-1].content if messages else "抱歉，我暂时无法回答这个问题"

    # 保存历史
    if req.session_id:
        history.append({"role": "user", "content": req.query})
        history.append({"role": "assistant", "content": answer})
        # 保留最近 20 条
        if len(history) > 20:
            _session_store[req.session_id] = history[-20:]

    # 获取 shard 数据
    music_shard = result.get('music_shard', {})
    composition_shard = result.get('composition_shard', {})
    version_shard = result.get('version_shard', {})

    return ChatResponse(
        answer=answer,
        music_list=music_shard.get('music_list'),
        composition_result=composition_shard.get('composition_result'),
        state_version=version_shard.get('state_version', 0)
    )


@app.post("/reset", summary="清空会话历史")
def reset_session(session_id: str):
    """清空指定会话的历史"""
    if session_id in _session_store:
        del _session_store[session_id]
    return {"status": "ok", "message": f"会话 {session_id} 已清空"}


@app.get("/tools", summary="列出可用 MCP 工具")
def list_tools():
    """返回所有已注册的 MCP 工具（Layer 1 元信息）"""
    from mcp.client import get_mcp_client
    client = get_mcp_client()
    return {"tools": client.list_tools(layer=1)}


# ============================================================
# 本地启动
# ============================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)