from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_fixed
from pyncm.apis.cloudsearch import GetSearchResult, SONG, PLAYLIST
from pyncm.apis.playlist import GetPlaylistAllTracks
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

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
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


# ============================================================
# 热门歌单搜索（按关键词搜歌单，拉取歌单内歌曲）
# ============================================================
class HotPlaylistSchema(BaseModel):
    keyword: str = Field(description="歌手名或风格关键词，如'周杰伦'、'摇滚'")


class HotPlaylistSearchSkill:
    name = "hot-playlist-search"
    description = "根据关键词搜索热门歌单，返回歌单内的歌曲列表"
    schema = HotPlaylistSchema
    fallback = []

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
    def run(self, params):
        try:
            validated = self.schema(**params)
        except Exception as e:
            return f"参数错误: {str(e)}"

        keyword = validated.keyword.strip()
        if not keyword:
            return []

        try:
            # 直接搜歌曲，多取一些用于去重
            print(f"[HotPlaylist] 搜索关键词: {keyword}")
            data = GetSearchResult(keyword, stype=SONG, limit=50)
            raw_tracks = data.get('result', {}).get('songs', [])

            if not raw_tracks:
                return self.fallback

            # 判断关键词是歌手名还是风格：
            # 如果主歌手名包含关键词 → 是歌手搜索，严格过滤
            # 否则 → 是风格/情绪搜索，不过滤
            artist_tracks = [t for t in raw_tracks if keyword in t['ar'][0]['name']]
            if artist_tracks:
                # 歌手搜索：只保留主歌手匹配的，去重
                seen_names = set()
                final = []
                for t in artist_tracks:
                    key = f"{t['name']}_{t['ar'][0]['name']}"
                    if key not in seen_names:
                        seen_names.add(key)
                        final.append({
                            "name": t['name'],
                            "artist": t['ar'][0]['name'],
                            "id": t['id'],
                            "duration": t['dt'] // 1000
                        })
                print(f"[HotPlaylist] 歌手模式，返回 {len(final)} 首")
                return final[:20]
            else:
                # 风格搜索：返回全部，去重
                seen_names = set()
                final = []
                for t in raw_tracks:
                    key = f"{t['name']}_{t['ar'][0]['name']}"
                    if key not in seen_names:
                        seen_names.add(key)
                        final.append({
                            "name": t['name'],
                            "artist": t['ar'][0]['name'],
                            "id": t['id'],
                            "duration": t['dt'] // 1000
                        })
                print(f"[HotPlaylist] 风格模式，返回 {len(final)} 首")
                return final[:20]

        except Exception as e:
            print(f"[HotPlaylist] 搜索失败: {e}")
            return self.fallback


hot_playlist_skill = HotPlaylistSearchSkill()


# ============================================================
# 新歌推荐（搜索独立新歌歌单，拉取最新歌曲）
# ============================================================
class NewSongsSchema(BaseModel):
    pass  # 无需参数


class NewSongsSearchSkill:
    name = "new-songs-search"
    description = "搜索独立音乐新歌歌单，返回最新歌曲列表"
    schema = NewSongsSchema
    fallback = [
        {"name": "山海", "artist": "草东没有派对", "genre": "摇滚"},
        {"name": "理想三旬", "artist": "陈鸿宇", "genre": "民谣"}
    ]

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
    def run(self, params):
        try:
            # 搜索独立新歌相关歌单
            search_queries = ["独立 新歌", "华语新歌推荐"]
            tracks = []

            for query in search_queries:
                print(f"[NewSongs] 搜索歌单: {query}")
                data = GetSearchResult(query, stype=PLAYLIST, limit=5)
                playlists = data.get('result', {}).get('playlists', [])

                if not playlists:
                    continue

                # 遍历歌单，找到有歌曲的
                for pl in playlists:
                    pl_id = pl['id']
                    pl_name = pl['name']
                    print(f"[NewSongs] 拉取歌单: {pl_name} (id={pl_id})")
                    try:
                        result = GetPlaylistAllTracks(pl_id)
                        pl_tracks = result.get('songs', [])
                        if pl_tracks:
                            tracks = [{
                                "name": t['name'],
                                "artist": t['ar'][0]['name'],
                                "id": t['id'],
                                "duration": t['dt'] // 1000
                            } for t in pl_tracks[:15]]
                            print(f"[NewSongs] 从歌单「{pl_name}」获取到 {len(tracks)} 首歌曲")
                            return tracks
                    except Exception as e:
                        print(f"[NewSongs] 歌单 {pl_name} 拉取失败: {e}")
                        continue

            # 所有歌单都失败，降级为直接搜"新歌"
            if not tracks:
                print(f"[NewSongs] 歌单搜索失败，降级为直接搜歌")
                data = GetSearchResult("2025新歌", stype=SONG, limit=10)
                raw = data.get('result', {}).get('songs', [])
                tracks = [{"name": t['name'], "artist": t['ar'][0]['name'], "id": t['id'], "duration": t['dt'] // 1000} for t in raw]

            return tracks if tracks else self.fallback

        except Exception as e:
            print(f"[NewSongs] 搜索失败: {e}")
            return self.fallback


new_songs_skill = NewSongsSearchSkill()