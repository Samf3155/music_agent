# agent/node.py - Agent 节点逻辑（使用 State V2 + MCP 工具）
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from config.setting import settings
from agent.state_v2 import MusicAgentStateV2
from mcp.client import get_mcp_client
from search_prompts import (
    GLOBAL_SYSTEM_PROMPT,
    get_intent_recognition_prompt,
    get_result_summarize_prompt
)
import json

# ============================================================
# LLM 初始化
# ============================================================
llm = ChatOpenAI(
    model=settings.LLM_MODEL,
    openai_api_base=settings.LLM_API_BASE,
    openai_api_key=settings.LLM_API_KEY,
    temperature=0.1
)
system_msg = SystemMessage(content=GLOBAL_SYSTEM_PROMPT)
mcp_client = get_mcp_client()


# ============================================================
# 节点 1：意图理解
# ============================================================
def intent_node(state: MusicAgentStateV2):
    """
    意图识别节点
    使用 LLM 分析用户意图，支持多轮对话上下文
    """
    query = state['query']
    chat_history = state.get('chat_history', [])
    print(f"\n[Intent Node] 用户输入: {query}")
    print(f"[Intent Node] 历史轮次: {len(chat_history) // 2}")

    # 传入历史上下文
    prompt = get_intent_recognition_prompt(query, chat_history)
    messages = [system_msg, HumanMessage(content=prompt)]
    print(f"[Intent Node] 发送意图识别请求到 LLM...")

    res = llm.invoke(messages)
    print(f"[Intent Node] LLM 原始响应: {res.content}")

    # 解析意图
    try:
        parsed = json.loads(res.content)
        if "intent" in parsed:
            intent = parsed["intent"]
        elif parsed.get("compose"):
            intent = "compose"
        elif parsed.get("recommend"):
            intent = "music_search"
        else:
            intent = "chitchat"
    except Exception:
        # 兜底：用关键词匹配
        if any(kw in query for kw in ["作曲", "写歌", "生成", "创作"]):
            intent = "compose"
        elif any(kw in query for kw in ["换一批", "不要", "不喜欢", "来点别的"]):
            intent = "refine" if chat_history else "music_search"
        elif any(kw in query for kw in ["类似的", "差不多的", "再来几首这种"]):
            intent = "similar" if chat_history else "music_search"
        elif any(kw in query for kw in ["只要", "不要", "去掉", "筛选"]):
            intent = "filter" if chat_history else "music_search"
        elif any(kw in query for kw in ["新歌", "最新", "新发行"]):
            intent = "new_songs"
        elif any(kw in query for kw in ["热门", "热歌", "流行"]):
            intent = "hot_songs"
        elif any(kw in query for kw in ["推荐", "找歌", "听歌", "播放", "有什么歌"]):
            intent = "music_search"
        else:
            intent = "chitchat"

    # 安全检查：没有历史时不能是 refine/similar/filter
    if intent in ('refine', 'similar', 'filter') and not chat_history:
        print(f"[Intent Node] 无历史，降级 {intent} → music_search")
        intent = "music_search"

    print(f"[Intent Node] 解析意图: {intent}")

    return {
        "intent_shard": {"intent": intent, "_writer": "intent_node"},
        "messages": [res],
        "version_shard": {"_writer": "intent_node"}
    }


# ============================================================
# 节点 2：音乐检索
# ============================================================
def retrieval_node(state: MusicAgentStateV2):
    """
    音乐检索节点
    根据意图分支：new_songs / hot_songs / music_search / refine / similar / filter
    """
    query = state['query']
    intent_shard = state['intent_shard']
    intent = intent_shard.get('intent', 'chitchat')
    chat_history = state.get('chat_history', [])

    # 从历史中提取上一轮推荐结果
    last_music_list = _get_last_recommendations(chat_history)

    print(f"[Retrieval Node] 收到请求，意图: {intent}")

    # 非推荐意图，直接跳过
    if intent not in ('music_search', 'hot_songs', 'new_songs', 'refine', 'similar', 'filter'):
        print(f"[Retrieval Node] 非推荐意图，跳过")
        return {
            "music_shard": {"music_list": [], "_writer": "retrieval_node"},
            "version_shard": {"_writer": "retrieval_node"}
        }

    music_list = []

    # ---- 新歌推荐 ----
    if intent == 'new_songs':
        print(f"[Retrieval Node] 无关键词推新歌，搜索独立新歌歌单...")
        result = mcp_client.call_tool("new_songs_search", {})
        print(f"[Retrieval Node] MCP 调用结果: success={result.success}, error={result.error}")
        if result.success:
            music_list = result.data if isinstance(result.data, list) else []

    # ---- 热门歌曲 ----
    elif intent == 'hot_songs':
        search_prompt = f"""
从用户需求中提取歌手名或风格关键词。
用户需求: {query}

要求：
1. 只提取歌手名或音乐风格，去掉"热门"、"推荐"、"歌曲"等无关词
2. 用中文输出
3. 不要加解释，直接输出关键词
"""
        print(f"[Retrieval Node] 提取热门搜索关键词...")
        keyword = llm.invoke([system_msg, HumanMessage(content=search_prompt)]).content.strip()
        print(f"[Retrieval Node] 提取的关键词: {keyword}")
        if keyword:
            result = mcp_client.call_tool("hot_playlist_search", {"keyword": keyword})
            print(f"[Retrieval Node] MCP 调用结果: success={result.success}, error={result.error}")
            if result.success:
                music_list = result.data if isinstance(result.data, list) else []

    # ---- 普通搜索 ----
    elif intent == 'music_search':
        search_prompt = f"""
从用户需求中提取最适合网易云音乐搜索的关键词。
用户需求: {query}

要求：
1. 提取歌手名、歌名、风格、情绪等关键词
2. 用中文输出搜索词
3. 不要加解释，直接输出关键词
"""
        print(f"[Retrieval Node] 提取搜索关键词...")
        search_keywords = llm.invoke([system_msg, HumanMessage(content=search_prompt)]).content.strip()
        print(f"[Retrieval Node] 提取的搜索关键词: {search_keywords}")
        result = mcp_client.call_tool("music_search", {
            "query": search_keywords,
            "limit": 10
        })
        print(f"[Retrieval Node] MCP 调用结果: success={result.success}, error={result.error}")
        if result.success:
            music_list = result.data if isinstance(result.data, list) else []

    # ---- 换一批：排除已推荐的歌手 ----
    elif intent == 'refine':
        print(f"[Retrieval Node] 换一批，排除已推荐歌曲...")
        excluded_names = [s.get('name', '') for s in last_music_list]
        excluded_artists = list(set(s.get('artist', '') for s in last_music_list))
        search_prompt = f"""
用户想换一批歌曲推荐。之前推荐了这些歌手：{'、'.join(excluded_artists[:5])}
请生成一个新的搜索关键词，要求：
1. 和之前的歌手风格不同，换一个新的方向
2. 只输出一个关键词，不要序号，不要解释
3. 用中文输出
"""
        keyword = llm.invoke([system_msg, HumanMessage(content=search_prompt)]).content.strip()
        # 清理：只取第一行，去掉序号和引号
        keyword = keyword.split('\n')[0].strip().strip('"').strip('"').strip()
        if keyword and keyword[0].isdigit():
            keyword = keyword.split('.', 1)[-1].strip()
        print(f"[Retrieval Node] 换一批关键词: {keyword}")
        if keyword:
            result = mcp_client.call_tool("music_search", {"query": keyword, "limit": 10})
            if result.success:
                raw = result.data if isinstance(result.data, list) else []
                # 排除已推荐的歌曲名
                music_list = [s for s in raw if s.get('name', '') not in excluded_names]

    # ---- 类似推荐：基于上轮风格继续搜 ----
    elif intent == 'similar':
        print(f"[Retrieval Node] 基于上轮推荐搜索相似歌曲...")
        last_artists = list(set(s.get('artist', '') for s in last_music_list))[:3]
        search_prompt = f"""
用户想要和之前推荐类似的歌曲。之前推荐的歌手：{'、'.join(last_artists)}
请生成一个简短的搜索关键词，要求：
1. 优先推荐和这些歌手风格相似的其他歌手名
2. 只输出一个歌手名或风格名，不要序号，不要解释
3. 用中文输出
"""
        keyword = llm.invoke([system_msg, HumanMessage(content=search_prompt)]).content.strip()
        # 清理：只取第一行，去掉序号
        keyword = keyword.split('\n')[0].strip()
        if keyword and keyword[0].isdigit():
            keyword = keyword.split('.', 1)[-1].split('、', 1)[0].strip()
        print(f"[Retrieval Node] 相似搜索关键词: {keyword}")
        if keyword:
            result = mcp_client.call_tool("music_search", {"query": keyword, "limit": 10})
            if result.success:
                music_list = result.data if isinstance(result.data, list) else []

    # ---- 过滤：在上轮结果中筛选 ----
    elif intent == 'filter':
        print(f"[Retrieval Node] 在上轮结果中过滤...")
        filter_prompt = f"""
用户的过滤要求: {query}
上一轮推荐的歌曲: {[s.get('name','') + ' - ' + s.get('artist','') for s in last_music_list[:10]]}

请提取过滤条件，严格返回JSON格式:
{{"exclude_artists": [...], "exclude_keywords": [...], "include_keywords": [...]}}

规则：
- exclude_artists: 用户不要的歌手
- exclude_keywords: 用户不要的特征（如"Live"、"伴奏"）
- include_keywords: 用户想要的特征（如"国语"、"慢歌"）
- 不确定的字段留空数组
"""
        filter_result = llm.invoke([system_msg, HumanMessage(content=filter_prompt)]).content.strip()
        print(f"[Retrieval Node] 过滤条件: {filter_result}")
        try:
            filters = json.loads(filter_result)
        except Exception:
            filters = {"exclude_artists": [], "exclude_keywords": [], "include_keywords": []}

        # 在上轮结果上过滤
        music_list = last_music_list
        if filters.get("exclude_artists"):
            music_list = [s for s in music_list if s.get('artist', '') not in filters["exclude_artists"]]
        if filters.get("exclude_keywords"):
            for kw in filters["exclude_keywords"]:
                music_list = [s for s in music_list if kw not in s.get('name', '')]
        if filters.get("include_keywords"):
            for kw in filters["include_keywords"]:
                # 优先保留包含关键词的
                matched = [s for s in music_list if kw in s.get('name', '') or kw in s.get('artist', '')]
                if matched:
                    music_list = matched

    print(f"[Retrieval Node] 搜索到 {len(music_list)} 首歌曲")
    for i, song in enumerate(music_list[:3], 1):
        print(f"[Retrieval Node]   {i}. {song.get('name', '未知')} - {song.get('artist', '未知')}")

    return {
        "music_shard": {"music_list": music_list, "_writer": "retrieval_node"},
        "version_shard": {"_writer": "retrieval_node"}
    }


def _get_last_recommendations(chat_history: list) -> list:
    """从历史中提取上一轮推荐的歌曲列表"""
    if not chat_history:
        return []
    # 从后往前找最近的 assistant 回复
    # 我们需要从 music_shard 中提取，但 history 里只有文本
    # 所以返回空，让 LLM 从对话历史中推断
    # 这是一个简化实现，后续可以存结构化历史
    return []


# ============================================================
# 节点 3：曲风分析
# ============================================================
def analysis_node(state: MusicAgentStateV2):
    """
    曲风分析节点
    使用 MCP genre_analysis 工具分析曲风特征
    """
    query = state['query']
    intent_shard = state['intent_shard']
    music_shard = state['music_shard']
    intent = intent_shard.get('intent', 'chitchat')
    has_compose = (intent == 'compose')

    # 二次校验：只有用户明确说了作曲/写歌/生成，才进行分析
    user_wants_compose = any(keyword in query for keyword in ["作曲", "写歌", "生成", "创作", "编曲"])
    has_compose = has_compose and user_wants_compose

    print(f"[Analysis Node] 意图: {intent}, 用户明确要求作曲: {user_wants_compose}, 最终决定: {has_compose}")

    # 如果不需要作曲，直接跳过
    if not has_compose:
        print(f"[Analysis Node] 无需作曲，跳过")
        return {
            "version_shard": {"_writer": "analysis_node"}
        }

    music_list = music_shard.get('music_list', [])
    print(f"[Analysis Node] 待分析歌曲数量: {len(music_list)}")

    if not music_list:
        # 无歌曲时使用兜底曲风
        print(f"[Analysis Node] 无歌曲，使用兜底曲风")
        genre_features = {
            "genre": "流行",
            "tempo": 100,
            "key": "C Major",
            "instruments": ["钢琴", "吉他"]
        }
    else:
        # 通过 MCP 调用曲风分析工具
        print(f"[Analysis Node] 调用曲风分析工具...")
        result = mcp_client.call_tool("genre_analysis", {
            "music_list": music_list
        })
        if result.success:
            genre_features = result.data if isinstance(result.data, dict) else {}
            print(f"[Analysis Node] 曲风分析结果: {genre_features}")
        else:
            print(f"[Analysis Node] 曲风分析失败: {result.error}")
            genre_features = {
                "genre": "流行",
                "tempo": 100,
                "key": "C Major",
                "instruments": ["钢琴", "吉他"]
            }

    return {
        "music_shard": {"genre_features": genre_features, "_writer": "analysis_node"},
        "version_shard": {"_writer": "analysis_node"}
    }


# ============================================================
# 节点 4：AI 作曲
# ============================================================
def composition_node(state: MusicAgentStateV2):
    """
    AI 作曲节点
    使用 MCP composition 工具生成定制化音乐
    """
    query = state['query']
    intent_shard = state['intent_shard']
    music_shard = state['music_shard']
    intent = intent_shard.get('intent', 'chitchat')
    has_compose = (intent == 'compose')

    # 二次校验：只有用户明确说了作曲/写歌/生成，才真正调用 API
    user_wants_compose = any(keyword in query for keyword in ["作曲", "写歌", "生成", "创作", "编曲"])
    has_compose = has_compose and user_wants_compose

    print(f"[Composition Node] 意图: {intent}, 用户明确要求作曲: {user_wants_compose}, 最终决定: {has_compose}")

    # 如果不需要作曲，直接跳过
    if not has_compose:
        print(f"[Composition Node] 无需作曲，跳过")
        return {
            "composition_shard": {"composition_result": None, "_writer": "composition_node"},
            "version_shard": {"_writer": "composition_node"}
        }

    genre_features = music_shard.get('genre_features', {})
    print(f"[Composition Node] 曲风特征: {genre_features}")

    if not genre_features:
        genre_features = {
            "genre": "流行",
            "tempo": 100,
            "key": "C Major"
        }

    # 通过 MCP 调用作曲工具
    print(f"[Composition Node] 调用 MiniMax AI 作曲 API...")
    result = mcp_client.call_tool("composition", {
        "genre_features": genre_features,
        "duration": 30
    })

    if result.success:
        composition_result = result.data
        print(f"[Composition Node] 作曲成功: {composition_result}")
    else:
        composition_result = f"作曲失败: {result.error}"
        print(f"[Composition Node] 作曲失败: {result.error}")

    return {
        "composition_shard": {"composition_result": composition_result, "_writer": "composition_node"},
        "version_shard": {"_writer": "composition_node"}
    }


# ============================================================
# 节点 5：结果汇总
# ============================================================
def summarize_node(state: MusicAgentStateV2):
    """
    结果汇总节点
    将推荐结果和作曲结果整理成自然语言回答，支持多轮上下文
    """
    query = state['query']
    music_shard = state['music_shard']
    composition_shard = state['composition_shard']
    chat_history = state.get('chat_history', [])

    music_list = music_shard.get('music_list') or []
    composition_result = composition_shard.get('composition_result')

    print(f"[Summarize Node] 待汇总歌曲数量: {len(music_list)}")
    print(f"[Summarize Node] 作曲结果: {composition_result}")

    # composition_result 可能是 string（错误信息），统一处理
    if isinstance(composition_result, str):
        composition_result = None

    # 重要：如果没有搜索到歌曲，直接返回"未找到"提示，不调用 LLM
    # 避免 LLM 凭空编造歌曲（幻觉问题）
    # 但 chitchat 情况需要用 LLM 直接回答
    if not music_list and not composition_result:
        from langchain_core.messages import AIMessage
        intent = state.get('intent_shard', {}).get('intent', '')
        if intent == 'chitchat':
            # 闲聊：用 LLM 直接回答
            print(f"[Summarize Node] 闲聊模式，直接回答...")
            res = llm.invoke([system_msg, HumanMessage(content=query)])
            return {
                "messages": [res],
                "version_shard": {"_writer": "summarize_node"}
            }
        elif chat_history:
            no_result_msg = AIMessage(content=f"抱歉，我没有找到相关结果，换个关键词试试吧~")
        else:
            no_result_msg = AIMessage(content=f"抱歉，我暂时无法回答这个问题。您可以试试：\n1. 推荐几首新歌\n2. 周杰伦的热门歌\n3. 帮我作一首曲子")
        return {
            "messages": [no_result_msg],
            "version_shard": {"_writer": "summarize_node"}
        }

    # 构造汇总 prompt（带历史上下文）
    prompt = get_result_summarize_prompt(
        user_query=query,
        recommend_music_list=music_list,
        composition_result=composition_result,
        chat_history=chat_history
    )

    print(f"[Summarize Node] 调用 LLM 汇总结果...")
    res = llm.invoke([system_msg, HumanMessage(content=prompt)])
    print(f"[Summarize Node] 汇总完成")

    return {
        "messages": [res],
        "version_shard": {"_writer": "summarize_node"}
    }
