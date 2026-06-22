"""
MCP 工具注册装饰器
简化工具注册流程
"""
from functools import wraps
from mcp.protocol import MCPTool, MCPToolRegistry


def register_tool(name: str = None, description: str = "", lazy: bool = False, context_factory=None):
    """
    工具注册装饰器

    Args:
        name: 工具名称
        description: 工具描述
        lazy: 是否延迟加载 Layer 2
        context_factory: Layer 3 上下文工厂函数（懒加载 skill 实例等重资源）

    Usage:
        @register_tool(name="music_search", description="搜索音乐", context_factory=_load_skill)
        class MusicSearchTool(MCPTool):
            ...
    """
    def decorator(cls):
        tool_name = name or cls.__name__
        tool = cls()
        if not hasattr(tool, 'name') or not tool.name:
            tool.name = tool_name
        if description:
            tool.description = description

        MCPToolRegistry.register(tool, lazy=lazy, context_factory=context_factory)
        return cls
    return decorator
