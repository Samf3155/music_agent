from pydantic import BaseModel, Field
import requests
import os
from config.setting import settings

# 参数Schema
class CompositionSchema(BaseModel):
    genre_features: dict = Field(description="曲风特征")
    duration: int = Field(default=30, ge=5, le=300, description="作曲时长，秒")
    instruments: list = Field(default=None, description="指定乐器")

# Skill主体
class AICompositionSkill:
    name = "ai-composition"
    description = "根据曲风特征生成同风格的定制化AI乐曲"
    schema = CompositionSchema

    def __init__(self):
        self.api_key = settings.MINIMAX_API_KEY
        self.api_base = "https://api.minimaxi.com/v1"
        self.model = "music-2.6"

    def run(self, params):
        try:
            validated = self.schema(**params)

            if not self.api_key:
                return "作曲失败: 未配置 MINIMAX_API_KEY，请检查 .env 文件"

            # 构造Prompt（严格按文档：prompt描述风格、情绪、场景）
            genre = validated.genre_features.get('genre', '流行')
            tempo = validated.genre_features.get('tempo', 100)
            key = validated.genre_features.get('key', 'C')
            prompt = f"{genre}, tempo {tempo} BPM, key {key}"
            if validated.instruments:
                prompt += f", instruments: {','.join(validated.instruments)}"

            # 调用 MiniMax music-2.6 API（严格按官方文档）
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": self.model,
                "prompt": prompt,
                "output_format": "url",
                "is_instrumental": True
            }

            response = requests.post(
                f"{self.api_base}/music_generation",
                headers=headers,
                json=payload,
                timeout=180
            )

            if response.status_code != 200:
                return f"作曲失败: API返回错误 {response.status_code} - {response.text}"

            result = response.json()
            base_resp = result.get("base_resp", {})
            if base_resp.get("status_code") != 0:
                return f"作曲失败: {base_resp.get('status_msg', '未知错误')}"

            # 按文档格式解析：data.audio 是音频URL
            audio_url = result.get("data", {}).get("audio", "")
            if not audio_url:
                return f"作曲失败: 响应中无音频地址 {result}"

            # 下载音频文件到 composition 文件夹
            composition_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "composition")
            os.makedirs(composition_dir, exist_ok=True)
            # 序号：统计已有文件数量 + 1
            existing = len([f for f in os.listdir(composition_dir) if f.endswith('.mp3')])
            file_path = os.path.join(composition_dir, f"composition_{existing + 1:03d}.mp3")
            audio_response = requests.get(audio_url, timeout=120)
            if audio_response.status_code == 200:
                with open(file_path, "wb") as f:
                    f.write(audio_response.content)
            else:
                return f"作曲失败: 音频下载失败"

            return {
                "audio_url": audio_url,
                "duration": result.get("extra_info", {}).get("music_duration", 0) // 1000,
                "file_path": file_path,
                "prompt": prompt
            }
        except requests.exceptions.Timeout:
            return "作曲失败: 请求超时，请稍后再试"
        except Exception as e:
            return f"作曲失败: {str(e)}，你可以稍后再试"

ai_composition_skill = AICompositionSkill()