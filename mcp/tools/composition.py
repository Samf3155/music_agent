"""
MCP 工具 - AI 作曲
"""
from typing import Any, Dict
from mcp.protocol import MCPTool, ToolResult
from mcp.registry import register_tool


def _load_composition_context():
    from skills.ai_composition.run import ai_composition_skill
    return ai_composition_skill


@register_tool(name="composition", description="根据曲风特征生成定制化AI乐曲", context_factory=_load_composition_context)
class CompositionTool(MCPTool):
    """AI 作曲工具"""

    name = "composition"
    description = "根据曲风特征生成定制化AI乐曲"
    input_schema = {
        "type": "object",
        "properties": {
            "genre_features": {
                "type": "object",
                "description": "曲风特征，包含 genre, tempo, key, instruments"
            },
            "duration": {
                "type": "integer",
                "default": 30,
                "description": "作曲时长，秒，5-300"
            },
            "instruments": {
                "type": "array",
                "description": "指定乐器列表"
            }
        },
        "required": ["genre_features"]
    }
    output_schema = {
        "type": "object",
        "properties": {
            "composition_result": {"type": "object"}
        }
    }

    def execute(self, params: Dict[str, Any]) -> ToolResult:
        """执行 AI 作曲"""
        try:
            if not self.validate_params(params):
                return ToolResult.fail("Invalid params: missing required field 'genre_features'")

            call_params = {"genre_features": params["genre_features"]}
            if "duration" in params:
                call_params["duration"] = params["duration"]
            if "instruments" in params:
                call_params["instruments"] = params["instruments"]

            skill = self._context
            result = skill.run(call_params)

            # ai_composition_skill.run 可能返回字符串（错误信息）或 dict（成功结果）
            if isinstance(result, str):
                return ToolResult.fail(result)

            return ToolResult.ok(result)
        except Exception as e:
            return ToolResult.fail(f"Composition failed: {str(e)}")