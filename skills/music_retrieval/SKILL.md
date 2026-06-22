---
name: music-retrieval
description: 根据关键词检索符合要求的音乐，支持按类型、情绪、年代筛选，仅用于音乐推荐场景
schema:
  type: object
  required: [query]
  properties:
    query: { type: string, description: 搜索关键词，比如'治愈后摇' }
    music_type: { type: string, enum: [track, playlist, artist], default: track }
    limit: { type: integer, minimum: 1, maximum: 50, default: 10 }
how-it-works:
  1. 校验参数合法性
  2. 调用网易云搜索接口 API检索音乐
  3. 格式化返回结果
failure-handling:
  retry:
    max: 2
    delay: exponential (500ms, 1000ms)
    skip-codes: [400,401,403]
  fallback: 本地兜底推荐列表
  timeout: 5s
---