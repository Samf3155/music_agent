"""
MCP 工具 - 曲风分析
"""
from typing import Any, Dict
from mcp.protocol import MCPTool, ToolResult
from mcp.registry import register_tool


def _load_genre_analysis_context():
    from skills.genre_analysis.run import genre_analysis_skill
    return genre_analysis_skill


@register_tool(name="genre_analysis", description="分析音乐列表的曲风特征，用于AI作曲参考", context_factory=_load_genre_analysis_context)
class GenreAnalysisTool(MCPTool):
    """曲风分析工具"""

    name = "genre_analysis"
    description = "分析音乐列表的曲风特征，用于AI作曲参考"
    input_schema = {
        "type": "object",
        "properties": {
            "music_list": {
                "type": "array",
                "description": "推荐的音乐列表"
            }
        },
        "required": ["music_list"]
    }
    output_schema = {
        "type": "object",
        "properties": {
            "genre_features": {"type": "object"}
        }
    }

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        """执行曲风分析"""
        try:
            if not self.validate_params(params):
                return ToolResult.fail("Invalid params: missing required field 'music_list'")

            skill = self._context
            result = skill.run({
                "music_list": params["music_list"]
            })

            if isinstance(result, str):
                return ToolResult.fail(f"Genre analysis failed: {result}")

            return ToolResult.ok(result)
        except Exception as e:
            return ToolResult.fail(f"Genre analysis failed: {str(e)}")