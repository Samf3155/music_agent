# app/graph.py - 共享的 LangGraph 工作流定义
# main.py (Web API) 和 main2.py (CLI) 共用此模块，避免重复代码
from langgraph.graph import StateGraph, END
from agent.state_v2 import MusicAgentStateV2, create_initial_state
from agent.node import (
    intent_node, retrieval_node, analysis_node,
    composition_node, summarize_node
)


# ============================================================
# 条件路由函数
# ============================================================

def route_intent(state: MusicAgentStateV2):
    """根据意图决定下一个节点"""
    intent = state['intent_shard'].get('intent', 'chitchat')
    # 作曲意图先走检索再走分析
    if intent == 'compose':
        return "retrieval"
    # 所有推荐/搜索/多轮意图走检索
    if intent in ('music_search', 'hot_songs', 'new_songs', 'refine', 'similar', 'filter'):
        return "retrieval"
    # 闲聊直接汇总
    return "summarize"


def route_after_retrieval(state: MusicAgentStateV2):
    """检索后的路由"""
    intent = state['intent_shard'].get('intent', 'chitchat')
    if intent == 'compose':
        return "analysis"
    return "summarize"


def route_after_analysis(state: MusicAgentStateV2):
    """分析后的路由（作曲是分析后的唯一分支）"""
    return "composition"


# ============================================================
# 构建 LangGraph 工作流
# ============================================================

def build_graph():
    """构建并编译 LangGraph 工作流，供 Web / CLI 共用"""
    workflow = StateGraph(MusicAgentStateV2)

    # 添加节点
    workflow.add_node("intent", intent_node)
    workflow.add_node("retrieval", retrieval_node)
    workflow.add_node("analysis", analysis_node)
    workflow.add_node("composition", composition_node)
    workflow.add_node("summarize", summarize_node)

    # 设置入口
    workflow.set_entry_point("intent")

    # 条件边
    workflow.add_conditional_edges("intent", route_intent)
    workflow.add_conditional_edges("retrieval", route_after_retrieval)
    workflow.add_conditional_edges("analysis", route_after_analysis)

    # 固定边
    workflow.add_edge("composition", "summarize")
    workflow.add_edge("summarize", END)

    return workflow.compile()


# 全局单例，启动时编译一次
graph_app = build_graph()


def chat(query: str, chat_history: list = None) -> str:
    """
    执行一次完整的对话流程，返回最终文本回答。
    支持传入历史对话实现多轮交互。

    Args:
        query: 用户输入
        chat_history: 历史对话 [{"role":"user/assistant","content":"..."}]

    Returns:
        助手回答文本
    """
    inputs = create_initial_state(query, chat_history=chat_history or [])
    result = graph_app.invoke(inputs)

    # 从顶层 messages 获取最后一条消息
    messages = result.get('messages', [])
    return messages[-1].content if messages else "抱歉，我暂时无法回答"


class MusicSession:
    """
    多轮音乐对话会话
    自动维护 chat_history，支持上下文连续推荐
    """

    def __init__(self):
        self.chat_history = []

    def chat(self, query: str) -> str:
        """执行一轮对话，自动保存历史"""
        answer = chat(query, chat_history=self.chat_history)

        # 保存本轮对话到历史
        self.chat_history.append({"role": "user", "content": query})
        self.chat_history.append({"role": "assistant", "content": answer})

        # 保留最近 10 轮（20 条），防止历史过长
        if len(self.chat_history) > 20:
            self.chat_history = self.chat_history[-20:]

        return answer

    def reset(self):
        """清空会话历史"""
        self.chat_history = []
