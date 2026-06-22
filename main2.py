from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import MusicAgentState
from agent.node import intent_node, retrieval_node, analysis_node, composition_node, summarize_node
from config.setting import settings
import json

# 初始化LLM
llm = ChatOpenAI(
    model=settings.LLM_MODEL,
    openai_api_base=settings.LLM_API_BASE,
    openai_api_key=settings.LLM_API_KEY,
    temperature=0.1
)
system_msg = SystemMessage(content=settings.SYSTEM_PROMPT)

def route_intent(state: MusicAgentState):
    intent = state['intent']
    if intent.get('recommend', False):
        return "retrieval"
    elif intent.get('compose', False):
        return "composition"
    else:
        return "summarize"

# 构建LangGraph工作流
from langgraph.graph import StateGraph, END
workflow = StateGraph(MusicAgentState)
workflow.add_node("intent", intent_node)
workflow.add_node("retrieval", retrieval_node)
workflow.add_node("analysis", analysis_node)
workflow.add_node("composition", composition_node)
workflow.add_node("summarize", summarize_node)
workflow.set_entry_point("intent")
workflow.add_conditional_edges("intent", route_intent)
workflow.add_edge("retrieval", "analysis")
workflow.add_edge("analysis", "composition")
workflow.add_edge("composition", "summarize")
workflow.add_edge("summarize", END)
graph_app = workflow.compile()

def chat(query: str):
    inputs = {"query": query, "messages": []}
    result = graph_app.invoke(inputs)
    return result['messages'][-1].content

if __name__ == "__main__":
    print("=" * 50)
    print("  智能音乐助手 CLI (输入 exit 退出)")
    print("=" * 50)
    while True:
        try:
            query = input("\n请输入：").strip()
            if query.lower() in ("exit", "quit", "q"):
                print("再见！")
                break
            if not query:
                continue
            print("\n[模型思考中...]")
            answer = chat(query)
            print(f"\n{answer}")
        except KeyboardInterrupt:
            print("\n\n再见！")
            break
        except Exception as e:
            print(f"\n错误: {e}")