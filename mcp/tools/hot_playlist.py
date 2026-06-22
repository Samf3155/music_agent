"""
MCP 工具 - 热门歌单搜索
"""
from typing import Any, Dict
from mcp.protocol import MCPTool, ToolResult
from mcp.registry import register_tool


def _load_hot_playlist_context():
    from skills.music_retrieval.run import hot_playlist_skill
    return hot_playlist_skill


@register_tool(name="hot_playlist_search", description="根据关键词搜索热门歌单，返回歌单内的歌曲列表", context_factory=_load_hot_playlist_context)
class HotPlaylistSearchTool(MCPTool):
    """热门歌单搜索工具"""

    name = "hot_playlist_search"
    description = "根据关键词搜索热门歌单，返回歌单内的歌曲列表"
    input_schema = {
        "type": "object",
        "properties": {
            "keyword": {
                "type": "string",
                "description": "歌手名或风格关键词，如'周杰伦'、'摇滚'"
            }
        },
        "required": ["keyword"]
    }
    output_schema = {
        "type": "object",
        "properties": {
            "music_list": {"type": "array"}
        }
    }

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        """执行热门歌单搜索"""
        try:
            if not self.validate_params(params):
                return ToolResult.fail("Invalid params: missing required field 'keyword'")

            skill = self._context
            result = skill.run({"keyword": params["keyword"]})

            if isinstance(result, str) and result.startswith("参数错误"):
                return ToolResult.fail(result)

            return ToolResult.ok(result)
        except Exception as e:
            return ToolResult.fail(f"Hot playlist search failed: {str(e)}")