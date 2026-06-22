"""
MCP Client - 统一工具调用入口
支持三层延迟加载，标准化所有工具调用
"""
from typing import Any, Dict, List, Optional
from mcp.protocol import MCPToolRegistry, ToolResult
from mcp.lazy_loader import get_lazy_loader
from mcp.tools import MusicSearchTool, GenreAnalysisTool, CompositionTool, HotPlaylistSearchTool, NewSongsSearchTool


class MCPClient:
    """
    MCP 统一客户端
    提供标准化的工具调用接口
    """
    _instance: Optional['MCPClient'] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._loader = get_lazy_loader()
        self._preload_tools()

    def _preload_tools(self):
        """预加载所有工具（Layer 1 元信息）"""
        # 导入并注册所有工具
        MusicSearchTool()
        GenreAnalysisTool()
        CompositionTool()
        HotPlaylistSearchTool()
        NewSongsSearchTool()

    def call_tool(self, tool_name: str, params: Dict[str, Any]) -> ToolResult:
        """
        调用工具的统一入口

        Args:
            tool_name: 工具名称
            params: 调用参数

        Returns:
            ToolResult: 标准化调用结果
        """
        return self._loader.call_tool(tool_name, params)

    def list_tools(self, layer: int = 1) -> List[Dict[str, Any]]:
        """
        列出可用工具

        Args:
            layer: 1=仅元信息，2=包含执行函数状态

        Returns:
            工具列表
        """
        return MCPToolRegistry.list_tools(layer=layer)

    def get_tool_info(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """获取工具元信息"""
        return MCPToolRegistry.get_tool(tool_name)


# 全局单例
_mcp_client: Optional[MCPClient] = None


def get_mcp_client() -> MCPClient:
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient()
    return _mcp_client


def mcp_call(tool_name: str, params: Dict[str, Any]) -> ToolResult:
    """
    快捷调用函数
    等同于 get_mcp_client().call_tool(tool_name, params)
    """
    return get_mcp_client().call_tool(tool_name, params)
