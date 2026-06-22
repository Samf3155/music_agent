from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_exponential
from pyncm.apis.cloudsearch import GetSearchResult, SONG
from config.setting import settings

# 参数Schema（完全不变，上层无感知）
class MusicRetrievalSchema(BaseModel):
    query: str = Field(description="搜索关键词，比如'治愈后摇'")
    limit: int = Field(default=10, ge=1, le=50, description="返回数量")

# Skill主体（只换了底层API调用，其他逻辑完全不变）
class MusicRetrievalSkill:
    name = "music-retrieval"
    description = "根据关键词检索符合要求的音乐，支持按类型、情绪、年代筛选"
    schema = MusicRetrievalSchema
    # 兜底结果（完全不变）
    fallback = [
        {"name": "山海", "artist": "草东没有派对", "genre": "摇滚"},
        {"name": "Summer", "artist": "久石让", "genre": "古典"}
    ]

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=500, max=2000))
    def run(self, params):
        # 1. 参数校验（完全不变）
        try:
            validated = self.schema(**params)
        except Exception as e:
            return f"参数错误: {str(e)}"

        # 2. 直接在代码里调用网易云官方API，就像spotipy一样！
        try:
            # 调用网易云搜索接口，pyncm帮你处理了加密、签名，你不用管
            data = GetSearchResult(validated.query, stype=SONG, limit=validated.limit)
            tracks = data.get('result', {}).get('songs', [])
            # 解析结果，转成和原来Spotify/第三方API完全一样的格式
            return [{
                "name": t['name'], 
                "artist": t['ar'][0]['name'],  # 艺术家
                "id": t['id'],                 # 音乐ID
                "duration": t['dt']//1000      # 时长，转成秒
            } for t in tracks]
        except Exception as e:
            # 3. 失败降级（完全不变）
            print(f"检索失败，触发兜底: {e}")
            return self.fallback

# 单例（完全不变）
music_retrieval_skill = MusicRetrievalSkill()