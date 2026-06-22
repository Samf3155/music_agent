"""
MCP 三层延迟加载器
Layer 1: 元信息（name/description/schema）- 立即加载
Layer 2: 执行逻辑（execute）- 首次调用时加载
Layer 3: 完整上下文（模型/配置）- 需要时加载
"""
from typing import Any, Callable, Dict, Optional
from mcp.protocol import MCPToolRegistry, ToolResult
import threading


class LazySkillLoader:
    """
    三层延迟加载器

    - Layer 1: 元信息（name、description、input_schema）立即加载，内存占用小
    - Layer 2: 执行函数（execute）在首次调用时加载
    - Layer 3: 完整上下文（模型实例、配置）在需要时加载
    """
    _lock = threading.Lock()

    def __init__(self):
        self._layer3_cache: Dict[str, Any] = {}
        self._layer3_loaded: Dict[str, bool] = {}

    def load_layer1(self) -> list[Dict[str, Any]]:
        """Layer 1: 加载所有工具的元信息"""
        return MCPToolRegistry.list_tools(layer=1)

    def load_layer2(self, tool_name: str) -> Optional[Callable]:
        """Layer 2: 懒加载工具执行函数（首次调用时触发）"""
        executor = MCPToolRegistry.get_executor(tool_name)
        return executor

    def load_layer3(self, tool_name: str, context_factory: Callable[[], Any]) -> Any:
        """Layer 3: 按需加载完整上下文"""
        if not self._layer3_loaded.get(tool_name, False):
            with self._lock:
                if not self._layer3_loaded.get(tool_name, False):
                    self._layer3_cache[tool_name] = context_factory()
                    self._layer3_loaded[tool_name] = True
        return self._layer3_cache.get(tool_name)

    def call_tool(self, tool_name: str, params: Dict[str, Any]) -> ToolResult:
        """
        统一工具调用入口（支持三层延迟加载）

        Layer 3 → Layer 2 顺序：
        1. 检查是否有 context_factory，首次执行时调用工厂加载 Layer 3
        2. 将加载的上下文注入工具实例的 _context 属性
        3. 获取 Layer 2 执行器并执行
        """
        # Layer 3: 按需加载完整上下文（skill 实例、API 客户端等）
        factory = MCPToolRegistry.get_context_factory(tool_name)
        if factory:
            context = self.load_layer3(tool_name, factory)
            tool = MCPToolRegistry.get_tool(tool_name)
            if tool and context is not None:
                tool._context = context
                print(f"[LazyLoader] Layer 3 加载完成: {tool_name}")

        # Layer 2: 获取执行器
        executor = self.load_layer2(tool_name)
        if executor is None:
            return ToolResult.fail(f"Tool '{tool_name}' not found")

        try:
            result = executor(params)
            # 如果已经是 ToolResult，直接返回（避免双重包装）
            if isinstance(result, ToolResult):
                return result
            return ToolResult.ok(result)
        except Exception as e:
            return ToolResult.fail(f"Tool execution failed: {str(e)}")

    def preload_layer1(self):
        """预热 Layer 1（启动时调用）"""
        return self.load_layer1()

    def clear_cache(self):
        """清空所有缓存"""
        with self._lock:
            self._layer3_cache.clear()
            self._layer3_loaded.clear()


_lazy_loader: Optional[LazySkillLoader] = None


def get_lazy_loader() -> LazySkillLoader:
    global _lazy_loader
    if _lazy_loader is None:
        _lazy_loader = LazySkillLoader()
    return _lazy_loader
