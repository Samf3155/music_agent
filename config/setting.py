import os
from dotenv import load_dotenv

#load_dotenv()

#取配置，覆盖系统环境变量
load_dotenv(override=True)

# 加载配置，所有配置从.env读，无硬编码
class Settings:
    # Spotify
    SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
    SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
    
    # Neo4j
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
    
    # LLM
    LLM_API_BASE = os.getenv("LLM_API_BASE", "http://localhost:11434/v1")
    LLM_API_KEY = os.getenv("LLM_API_KEY", "ollama")
    LLM_MODEL = os.getenv("LLM_MODEL", "qwen2:7b")
    
    # MiniMax API（用于AI作曲 music2.6）
    MINIMAX_API_KEY = os.getenv("MINIMAX_API_KEY")
    MINIMAX_API_BASE = os.getenv("MINIMAX_API_BASE", "https://api.minimax.chat/v1")
    MINIMAX_MODEL = os.getenv("MINIMAX_MODEL", "music-2.6-t2a")

    # System Prompt
    SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", """
你是一个专业的智能音乐助手，擅长华语音乐推荐和AI定制作曲，
回答要友好、清晰，用中文回复，优先推荐国内独立音乐人，不要推荐付费音乐。
""")

settings = Settings()