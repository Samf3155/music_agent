---
name: genre-analysis
description: 分析推荐音乐的曲风特征，提取节奏、调性、配器等信息，用于AI作曲
schema:
  type: object
  required: [music_list]
  properties:
    music_list: { type: array, description: 推荐的音乐列表 }
how-it-works:
  1. 校验输入
  2. 提取音乐的曲风、节奏特征
  3. 汇总成统一的特征格式
failure-handling:
  retry:
    max: 1
  fallback: 默认后摇曲风特征
  timeout: 3s
---