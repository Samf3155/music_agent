"""
MCP (Model Context Protocol) 模块
统一工具调用协议，支持 Skills 三层延迟加载
"""
from mcp.protocol import MCPTool, ToolCall, ToolResult, MCPToolRegistry

__all__ = ['MCPTool', 'ToolCall', 'ToolResult', 'MCPToolRegistry']
