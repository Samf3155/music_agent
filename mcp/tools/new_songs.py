"""
MCP 工具 - 新歌推荐
"""
from typing import Any, Dict
from mcp.protocol import MCPTool, ToolResult
from mcp.registry import register_tool


def _load_new_songs_context():
    from skills.music_retrieval.run import new_songs_skill
    return new_songs_skill


@register_tool(name="new_songs_search", description="搜索独立音乐新歌歌单，返回最新歌曲列表", context_factory=_load_new_songs_context)
class NewSongsSearchTool(MCPTool):
    """新歌推荐工具"""

    name = "new_songs_search"
    description = "搜索独立音乐新歌歌单，返回最新歌曲列表"
    input_schema = {
        "type": "object",
        "properties": {},
        "required": []
    }
    output_schema = {
        "type": "object",
        "properties": {
            "music_list": {"type": "array"}
        }
    }

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        """执行新歌推荐搜索"""
        try:
            skill = self._context
            result = skill.run({})
            return ToolResult.ok(result)
        except Exception as e:
            return ToolResult.fail(f"New songs search failed: {str(e)}")