# search_prompts.py
# 所有提示词统一管理，改这里就能调整Agent的行为，不用动业务代码
from config.setting import settings

# ==================================================
# 1. 全局系统提示（所有LLM调用都会自动带上）
# ==================================================
# 默认兜底提示，你可以在.env里加SYSTEM_PROMPT覆盖它
DEFAULT_GLOBAL_SYSTEM_PROMPT = """
你是一个专业的智能音乐助手，擅长华语音乐推荐和AI定制作曲，
回答要友好、清晰，用中文回复，优先推荐国内独立音乐人，不要推荐付费音乐。
"""
# 从配置加载，支持.env自定义
GLOBAL_SYSTEM_PROMPT = settings.SYSTEM_PROMPT

# ==================================================
# 2. 意图识别提示（用来判断用户是要推荐还是要作曲）
# ==================================================
def get_intent_recognition_prompt(user_query: str, chat_history: list = None) -> str:
    """
    意图识别，支持多轮对话上下文
    """
    # 构造历史上下文
    history_section = ""
    if chat_history:
        recent = chat_history[-6:]  # 最近3轮对话
        lines = []
        for h in recent:
            role = "用户" if h["role"] == "user" else "助手"
            lines.append(f"{role}: {h['content'][:200]}")
        history_section = f"""
    对话历史（供参考）:
    {chr(10).join(lines)}
    """

    return f"""
    分析用户的需求: {user_query}
    {history_section}
    严格返回JSON格式，不要加任何其他内容，格式必须如下:
    {{"intent": "意图类型"}}

    意图类型只能是以下之一：
    - "new_songs": 用户想听新歌，没有指定具体歌手或关键词
       例如："推荐几首新歌"、"有什么好听的新歌"
    - "hot_songs": 用户想听某个人或某种风格的热门歌曲，指定了关键词
       例如："周杰伦的热门歌"、"摇滚热门歌"
    - "music_search": 用户指定了具体歌手、歌名、风格，想搜索特定歌曲
       例如："播放苏打绿的歌"、"找一首叫晴天的歌"
    - "refine": 用户对上一轮推荐不满意，想换一批
       例如："换一批"、"不要这个"、"来点别的"、"不喜欢"
    - "similar": 用户想要和上一轮推荐类似的歌曲
       例如："再来几首类似的"、"我想要这种风格的"、"多来点这种"
    - "filter": 用户想在上一轮结果基础上筛选
       例如："只要慢歌"、"不要Live版"、"要国语的"、"去掉摇滚"
    - "compose": 用户明确要求作曲、写歌、生成音乐
       例如："帮我作一首曲子"、"生成一段摇滚音乐"
    - "chitchat": 用户只是闲聊，不涉及音乐推荐或作曲
       例如："你好"、"今天天气怎么样"

    规则：
    1. 有对话历史时，优先判断是否是 refine/similar/filter
    2. refine/similar/filter 必须有对话历史才能判断，没有历史时按普通推荐处理
    3. 不要脑补，用户没说的需求不要擅自添加
    4. 不要加任何解释，只返回JSON
    """

# ==================================================
# 3. 音乐检索提示（给检索用的语义增强提示）
# ==================================================
def get_music_search_prompt(user_query: str) -> str:
    """
    你可以改这里的检索规则，比如调整搜索的偏好
    """
    return f"""
    为用户的需求「{user_query}」生成最适合的音乐搜索关键词，
    优先匹配华语音乐，优先匹配最近3年的新歌，
    不要加无关的内容，只返回关键词。
    """

# ==================================================
# 4. 结果汇总提示（把推荐、作曲的结果整理成自然回答）
# ==================================================
def get_result_summarize_prompt(
    user_query: str,
    recommend_music_list: list,
    composition_result,
    chat_history: list = None
) -> str:
    """
    结果汇总，支持多轮对话上下文
    """
    has_composition = composition_result and isinstance(composition_result, dict) and composition_result.get("audio_url")

    if has_composition:
        duration = composition_result.get('duration', 0)
        prompt = composition_result.get('prompt', '未知')
        file_path = composition_result.get('file_path', '')
        audio_url = composition_result.get('audio_url', '')
        composition_section = f"""
    另外，我们为您生成了一首定制化AI乐曲：
    - 风格描述：{prompt}
    - 时长：约 {duration} 秒
    - 文件路径：{file_path}
    - 下载链接：{audio_url}
    """
    else:
        composition_section = ""

    # 多轮上下文
    history_section = ""
    if chat_history:
        recent = chat_history[-4:]  # 最近2轮
        lines = []
        for h in recent:
            role = "用户" if h["role"] == "user" else "助手"
            lines.append(f"{role}: {h['content'][:200]}")
        history_section = f"""
    之前的对话:
    {chr(10).join(lines)}

    注意：如果这是用户要求"换一批"或"类似的"，请在回答中体现上下文关联，
    比如"为您换了一批..."或"根据您刚才听的XX风格..."。
    """

    return f"""
    用户的需求是: {user_query}
    {history_section}
    我们为用户找到的推荐音乐是: {recommend_music_list}
    {composition_section}

    请整理成友好的中文回答，格式要求：
    1. 开头先打招呼，比如"您好~我为您找到了这些内容👇"
    2. 推荐音乐部分，用列表列出来，每一行是「歌名 - 歌手」
    3. 只有在真正生成了AI曲子时才描述作曲结果，包含风格、时长、文件路径（或下载链接）
    4. 结尾加一句："如果需要调整，随时告诉我哦~"
    5. 整体要亲切自然，不要太生硬
    6. 重要：如果用户只是要推荐歌曲，不要主动提及AI作曲！
    """

# ==================================================
# 5. 知识库检索增强提示（给Neo4j/向量库检索用的）
# ==================================================
def get_knowledge_aug_prompt(user_query: str, knowledge_context: list) -> str:
    """
    用知识库的内容回答用户的问题，比如"后摇有什么推荐的歌手"
    """
    return f"""
    根据下面的音乐知识库，回答用户的问题: {user_query}
    知识库内容: {knowledge_context}
    规则：
    1. 只能用知识库的内容回答，不知道就说"抱歉，我暂时没有相关信息"
    2. 不要编造信息，不要瞎编
    3. 用中文回答，清晰友好
    """
