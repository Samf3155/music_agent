# agent/nodes.py
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from config.setting import settings
from agent.state import MusicAgentState
# 导入统一管理的提示词
from search_prompts import (
    GLOBAL_SYSTEM_PROMPT,
    get_intent_recognition_prompt,
    get_result_summarize_prompt
)
# 导入标准化Skills
from skills.music_retrieval.run import music_retrieval_skill
from skills.genre_analysis.run import genre_analysis_skill
from skills.ai_composition.run import ai_composition_skill
import json

# ====================== 初始化 ======================
# 初始化LLM，兼容Ollama/OpenAI
llm = ChatOpenAI(
    model=settings.LLM_MODEL,
    openai_api_base=settings.LLM_API_BASE,
    openai_api_key=settings.LLM_API_KEY,
    temperature=0.1
)
# 全局系统提示，所有LLM调用自动带上
system_msg = SystemMessage(content=GLOBAL_SYSTEM_PROMPT)

# ====================== Agent节点 ======================
# 节点1：意图理解（用统一的提示词）
def intent_node(state: MusicAgentState):
    # 从统一提示库拿提示
    prompt = get_intent_recognition_prompt(state['query'])
    # 自动带上全局系统提示
    messages = [system_msg, HumanMessage(content=prompt)]
    
    res = llm.invoke(messages)
    # 意图解析兜底
    try:
        intent = json.loads(res.content)
    except:
        intent = {
            "recommend": True, 
            "compose": "作曲" in state['query'] or "写歌" in state['query']
        }
    return {"intent": intent, "messages": state['messages'] + [res]}

# 节点2：音乐检索（调用标准化Skill，无改动）
def retrieval_node(state: MusicAgentState):
    result = music_retrieval_skill.run({"query": state['query']})
    return {"music_list": result}

# 节点3：曲风分析（调用标准化Skill，无改动）
def analysis_node(state: MusicAgentState):
    result = genre_analysis_skill.run({"music_list": state['music_list']})
    return {"genre_features": result}

# 节点4：AI作曲（调用标准化Skill，无改动）
def composition_node(state: MusicAgentState):
    result = ai_composition_skill.run({"genre_features": state['genre_features']})
    return {"composition_result": result}

# 节点5：结果汇总（用统一的提示词）
def summarize_node(state: MusicAgentState):
    # 从统一提示库拿提示
    prompt = get_result_summarize_prompt(
        user_query=state['query'],
        recommend_music_list=state['music_list'],
        composition_result=state['composition_result']
    )
    # 自动带上全局系统提示
    messages = [system_msg, HumanMessage(content=prompt)]
    
    res = llm.invoke(messages)
    return {"messages": state['messages'] + [res]}