"""
MusicAgent State V2 - 业务分片 + 版本管控
解决多 Agent 并行脏写与上下文污染问题

LangGraph reducer 规则：
  - 只有顶层 key 上的 Annotated[type, reducer] 才会被 LangGraph 识别
  - 嵌套 TypedDict 内部的 Annotated 不生效
  - 因此 messages 和 version_history 放在顶层，用 Annotated 标注 reducer
"""
from typing import TypedDict, Optional, List, Dict, Any, Annotated
from datetime import datetime


# ============================================================
# Reducers (状态合并策略)
# ============================================================

def version_reducer(existing: dict, updates: dict) -> dict:
    """
    版本管控 Reducer：
    1. 递增版本号
    2. 记录变更历史（写入者、时间戳、变更字段）
    """
    existing = dict(existing)
    existing['state_version'] = existing.get('state_version', 0) + 1
    history_entry = {
        'version': existing['state_version'],
        'writer': updates.get('_writer', 'unknown'),
        'timestamp': datetime.now().isoformat(),
        'changed_fields': [k for k in updates.keys() if not k.startswith('_')]
    }
    existing['version_history'] = existing.get('version_history', []) + [history_entry]
    return existing


def message_reducer(existing: list, updates: list) -> list:
    """
    消息追加 Reducer：
    将新消息追加到已有消息列表末尾，而非覆盖。
    """
    if existing is None:
        existing = []
    if updates is None:
        return existing
    return existing + updates


# ============================================================
# 分片 State 定义
# ============================================================

class IntentShard(TypedDict):
    """意图分片 - 仅 intent_node 可写"""
    intent: Optional[str]
    _writer: str


class MusicDataShard(TypedDict):
    """音乐数据分片 - retrieval_node/analysis_node 可写"""
    music_list: Optional[List[Dict[str, Any]]]
    genre_features: Optional[Dict[str, Any]]
    _writer: str


class CompositionShard(TypedDict):
    """作曲分片 - composition_node 可写"""
    composition_result: Optional[Dict[str, Any]]
    _writer: str


# ============================================================
# 全局状态（分片合并）
# ============================================================

class MusicAgentStateV2(TypedDict):
    """
    Music Agent 全局状态 V2 - 业务分片 + 版本管控

    顶层 key 中带 Annotated 的会被 LangGraph 自动用 reducer 合并：
    - messages:       每个节点的输出追加到列表末尾
    - version_shard:  版本号递增 + 历史记录累积
    其余分片（intent_shard / music_shard / composition_shard）按默认行为覆盖。
    """
    query: str
    chat_history: List[Dict[str, str]]    # 多轮会话历史 [{"role":"user/assistant","content":"..."}]
    intent_shard: IntentShard
    music_shard: MusicDataShard
    composition_shard: CompositionShard
    # 这两个顶层 key 使用 Annotated + reducer，LangGraph 自动识别
    messages: Annotated[List[Any], message_reducer]
    version_shard: Annotated[dict, version_reducer]


def create_initial_state(query: str, chat_history: list = None) -> MusicAgentStateV2:
    """创建初始状态，支持传入会话历史"""
    return MusicAgentStateV2(
        query=query,
        chat_history=chat_history or [],
        intent_shard=IntentShard(intent=None, _writer='init'),
        music_shard=MusicDataShard(music_list=None, genre_features=None, _writer='init'),
        composition_shard=CompositionShard(composition_result=None, _writer='init'),
        messages=[],
        version_shard={"state_version": 0, "version_history": []},
    )
