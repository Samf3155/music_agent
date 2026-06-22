"""
MCP 工具 - 网易云音乐搜索
"""
from typing import Any, Dict
from mcp.protocol import MCPTool, ToolResult
from mcp.registry import register_tool


# Layer 3: 懒加载 skill 实例（pyncm API 客户端等重资源）
def _load_music_search_context():
    from skills.music_retrieval.run import music_retrieval_skill
    return music_retrieval_skill


@register_tool(name="music_search", description="搜索网易云音乐曲库，支持按风格、情绪、歌手筛选", context_factory=_load_music_search_context)
class MusicSearchTool(MCPTool):
    """网易云音乐搜索工具"""

    name = "music_search"
    description = "搜索网易云音乐曲库，支持按风格、情绪、歌手筛选"
    input_schema = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "搜索关键词，如'苏打绿 摇滚'"
            },
            "limit": {
                "type": "integer",
                "default": 10,
                "description": "返回数量，1-50"
            }
        },
        "required": ["query"]
    }
    output_schema = {
        "type": "object",
        "properties": {
            "music_list": {"type": "array"}
        }
    }

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        """执行音乐搜索"""
        try:
            if not self.validate_params(params):
                return ToolResult.fail("Invalid params: missing required field 'query'")

            skill = self._context  # Layer 3 已加载
            result = skill.run({
                "query": params["query"],
                "limit": params.get("limit", 10)
            })

            if isinstance(result, str) and result.startswith("参数错误"):
                return ToolResult.fail(result)

            return ToolResult.ok(result)
        except Exception as e:
            return ToolResult.fail(f"Music search failed: {str(e)}")