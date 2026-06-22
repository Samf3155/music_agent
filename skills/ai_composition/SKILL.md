---
name: ai-composition
description: 根据曲风特征生成同风格的定制化AI乐曲
schema:
  type: object
  required: [genre_features]
  properties:
    genre_features: { type: object, description: 曲风特征 }
    duration: { type: integer, minimum:5, maximum:300, default:30, description: 作曲时长，秒 }
how-it-works:
  1. 校验参数
  2. 构造作曲 Prompt
  3. 调用 MiniMax Music-2.6 API 生成音频
failure-handling:
  retry:
    max: 1
  fallback: 生成失败提示
  timeout: 60s
---
