"""工具箱：用 @tool 把普通函数变成模型能用的工具。第 2 阶段起一直使用。"""
import inspect
import json
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from typing import Any, Callable, get_type_hints

from pydantic import BaseModel, ConfigDict, ValidationError, create_model

MAX_RESULT_CHARS = 6000


class ToolError(Exception):
    """工具主动抛出：告诉模型哪里不对，以及可以怎么办。"""


class FatalError(Exception):
    """模型无法补救的错误，例如密钥失效。直接终止整个 Agent。"""


@dataclass
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    func: Callable[..., Any]
    risk: str = "read"  # read 只读；write 会改变外部世界

    def schema(self) -> dict:
        """生成发给模型的说明书。"""
        params = self.args.model_json_schema()
        params.pop("title", None)
        for prop in params.get("properties", {}).values():
            prop.pop("title", None)
        return {"type": "function", "function": {
            "name": self.name, "description": self.description, "parameters": params}}


def tool(func=None, *, risk: str = "read"):
    """从函数的名称、文档字符串、类型标注，自动得到工具说明。"""
    def wrap(f) -> Tool:
        if not f.__doc__:
            raise ValueError(f"工具 {f.__name__} 必须写文档字符串，它就是给模型看的说明")
        hints = get_type_hints(f, include_extras=True)
        fields = {
            name: (hints[name], ... if p.default is inspect.Parameter.empty else p.default)
            for name, p in inspect.signature(f).parameters.items()
        }
        # extra="forbid"：模型多传了参数也算错，免得它以为生效了
        args = create_model(f.__name__, __config__=ConfigDict(extra="forbid"), **fields)
        return Tool(f.__name__, inspect.cleandoc(f.__doc__), args, f, risk)
    return wrap(func) if func else wrap


def to_text(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    if len(text) > MAX_RESULT_CHARS:
        text = text[:MAX_RESULT_CHARS] + f"\n……（共 {len(text)} 字，已截断，请缩小查询范围）"
    return text


def execute(tools: dict[str, Tool], name: str, raw_args: str, timeout: float = 30) -> str:
    """执行一次工具调用。除了 FatalError，任何错误都变成文字交还给模型。"""
    t = tools.get(name)
    if t is None:
        return f"错误：没有名为 {name} 的工具，可用的有 {', '.join(tools)}"
    try:
        args = t.args.model_validate_json(raw_args or "{}")
    except ValidationError as e:
        detail = "；".join(f"{'.'.join(map(str, d['loc'])) or '参数'}：{d['msg']}" for d in e.errors())
        return f"错误：参数不符合要求。{detail}"

    pool = ThreadPoolExecutor(max_workers=1)
    try:
        # 按字段逐个取值，而不是 model_dump()，这样嵌套的对象不会变成字典
        # model_extra 是模型定义之外的参数，只有 6-3 课的 MCP 工具会用到
        values = {k: getattr(args, k) for k in t.args.model_fields} | (args.model_extra or {})
        future = pool.submit(t.func, **values)
        return to_text(future.result(timeout=timeout))
    except FatalError:
        raise
    except ToolError as e:
        return f"错误：{e}"
    except FutureTimeout:
        return f"错误：{name} 超过 {timeout:g} 秒没有完成，请缩小范围或换个办法"
    except Exception as e:
        return f"错误：{name} 执行失败，{type(e).__name__}: {e}"
    finally:
        pool.shutdown(wait=False)  # Python 无法强行杀掉线程，这里只是不再等它
