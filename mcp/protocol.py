"""
MCP 协议定义 - Tool 基类、调用结果、注册表
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field


@dataclass
class ToolResult:
    """MCP 工具调用结果"""
    success: bool
    data: Any = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def ok(cls, data: Any, **metadata):
        return cls(success=True, data=data, metadata=metadata)

    @classmethod
    def fail(cls, error: str, **metadata):
        return cls(success=False, error=error, metadata=metadata)


@dataclass
class ToolCall:
    """MCP 工具调用请求"""
    name: str
    params: Dict[str, Any]
    call_id: Optional[str] = None


class MCPTool(ABC):
    """
    MCP 工具基类
    所有工具必须继承此类并实现 execute 方法

    Layer 3 延迟加载：
    - 子类覆盖 context_factory，返回一个可调用对象
    - LazySkillLoader 在首次执行前调用 context_factory，将结果存入 self._context
    - execute 方法通过 self._context 访问懒加载的 skill 实例
    """
    name: str = ""
    description: str = ""
    input_schema: Dict[str, Any] = {}
    output_schema: Dict[str, Any] = {}
    context_factory: Optional[Callable] = None  # Layer 3: 懒加载上下文工厂

    @abstractmethod
    def execute(self, params: Dict[str, Any]) -> ToolResult:
        """执行工具调用"""
        pass

    def validate_params(self, params: Dict[str, Any]) -> bool:
        """验证参数合法性"""
        required = self.input_schema.get('required', [])
        for field in required:
            if field not in params:
                return False
        return True


class MCPToolRegistry:
    """
    MCP 工具注册中心
    统一管理所有工具的注册与发现

    三层缓存：
    - Layer 1: 元信息（名称+描述+schema），启动时立即加载
    - Layer 2: 执行函数引用，首次调用时缓存
    - Layer 3: 上下文工厂（skill 实例等重资源），首次执行时调用
    """
    _tools: Dict[str, MCPTool] = {}
    _layer1_cache: Dict[str, Dict[str, Any]] = {}  # 元信息缓存
    _layer2_cache: Dict[str, Callable] = {}       # 执行函数缓存
    _layer3_factories: Dict[str, Callable] = {}   # 上下文工厂缓存

    @classmethod
    def register(cls, tool: MCPTool, lazy: bool = False, context_factory=None):
        """
        注册工具

        Args:
            tool: MCPTool 实例
            lazy: 是否延迟加载（Layer 2）
            context_factory: Layer 3 上下文工厂函数
        """
        cls._tools[tool.name] = tool
        # Layer 1: 元信息立即加载
        cls._layer1_cache[tool.name] = {
            "name": tool.name,
            "description": tool.description,
            "input_schema": tool.input_schema,
            "output_schema": tool.output_schema,
            "has_context_factory": context_factory is not None,
        }
        # Layer 2: 执行函数延迟加载
        if not lazy:
            cls._layer2_cache[tool.name] = tool.execute
        # Layer 3: 上下文工厂（如果提供了）
        if context_factory is not None:
            cls._layer3_factories[tool.name] = context_factory

    @classmethod
    def get_tool(cls, name: str) -> Optional[MCPTool]:
        """获取工具实例"""
        return cls._tools.get(name)

    @classmethod
    def get_executor(cls, name: str) -> Optional[Callable]:
        """获取工具执行函数（Layer 2 延迟加载）"""
        if name not in cls._layer2_cache:
            tool = cls._tools.get(name)
            if tool:
                cls._layer2_cache[name] = tool.execute
        return cls._layer2_cache.get(name)

    @classmethod
    def get_context_factory(cls, name: str) -> Optional[Callable]:
        """获取上下文工厂函数（Layer 3）"""
        return cls._layer3_factories.get(name)

    @classmethod
    def list_tools(cls, layer: int = 1) -> List[Dict[str, Any]]:
        """
        列出工具

        Args:
            layer: 1=仅元信息，2=包含执行函数引用，3=包含上下文加载状态
        """
        if layer == 1:
            return list(cls._layer1_cache.values())
        if layer == 2:
            return [
                {
                    **info,
                    "has_executor": name in cls._layer2_cache,
                }
                for name, info in cls._layer1_cache.items()
            ]
        return [
            {
                **info,
                "has_executor": name in cls._layer2_cache,
                "has_context": name in cls._layer3_factories,
            }
            for name, info in cls._layer1_cache.items()
        ]

    @classmethod
    def unregister(cls, name: str):
        """注销工具"""
        cls._tools.pop(name, None)
        cls._layer1_cache.pop(name, None)
        cls._layer2_cache.pop(name, None)
        cls._layer3_factories.pop(name, None)
