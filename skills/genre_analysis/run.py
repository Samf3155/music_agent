from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_fixed

# 参数Schema
class GenreAnalysisSchema(BaseModel):
    music_list: list = Field(description="推荐的音乐列表")

# Skill主体
class GenreAnalysisSkill:
    name = "genre-analysis"
    description = "分析推荐音乐的曲风特征，用于AI作曲"
    schema = GenreAnalysisSchema
    fallback = {"genre": "Post-Rock", "tempo": 100, "key": "C Major", "instruments": ["guitar", "drums"]}

    @retry(stop=stop_after_attempt(1), wait=wait_fixed(500))
    def run(self, params):
        try:
            validated = self.schema(**params)
            music_list = validated.music_list
            # 提取所有音乐的曲风，取最多的作为主曲风
            genres = [t.get('genre', 'Post-Rock') for t in music_list]
            main_genre = max(set(genres), key=genres.count)
            # 简单提取特征，生产可以用音频分析模型
            return {
                "genre": main_genre,
                "tempo": 100,
                "key": "C Major",
                "instruments": ["guitar", "piano"]
            }
        except Exception as e:
            print(f"分析失败，触发兜底: {e}")
            return self.fallback

genre_analysis_skill = GenreAnalysisSkill()