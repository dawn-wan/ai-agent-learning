"""链路追踪：给 mini_agent 加上 OpenTelemetry，不用改它的代码。"""
import os

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor, SpanExporter
from opentelemetry.trace import Status, StatusCode

from mini_agent import Agent, Result
from redact import redact

RECORD_CONTENT = os.getenv("TRACE_CONTENT") == "1"  # 默认不记录对话内容，只记录数字和名称


def setup(service: str = "my-agent", exporter: SpanExporter | None = None) -> TracerProvider:
    """不传 exporter 时，发送到 OTEL_EXPORTER_OTLP_ENDPOINT，默认是本机的 Jaeger。"""
    provider = TracerProvider(resource=Resource.create({"service.name": service}))
    if exporter:
        provider.add_span_processor(SimpleSpanProcessor(exporter))
    else:
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))  # 批量发送，不拖慢 Agent
    trace.set_tracer_provider(provider)
    return provider


def content(span, name: str, text: str) -> None:
    if RECORD_CONTENT:
        span.set_attribute(name, redact(text)[:2000])


class TracedAgent(Agent):
    """一次 run 是一条链路，里面每次调用模型、每次使用工具各是一段。"""

    def run(self, question, history=()) -> Result:
        with trace.get_tracer("agent").start_as_current_span("invoke_agent") as span:
            span.set_attribute("gen_ai.operation.name", "invoke_agent")
            content(span, "app.question", question)
            r = super().run(question, history)
            span.set_attributes({"app.steps": r.steps, "app.reason": r.reason,
                                 "app.total_tokens": r.input_tokens + r.output_tokens})
            content(span, "app.answer", r.text)
            if r.reason != "完成":
                span.set_status(Status(StatusCode.ERROR, r.reason))
            return r

    def _ask(self, messages, r):
        before = r.input_tokens, r.output_tokens
        with trace.get_tracer("agent").start_as_current_span(f"chat {self.model}") as span:
            message = super()._ask(messages, r)  # 出现异常时，OpenTelemetry 会自动记录
            span.set_attributes({
                "gen_ai.operation.name": "chat", "gen_ai.request.model": self.model,
                "gen_ai.usage.input_tokens": r.input_tokens - before[0],
                "gen_ai.usage.output_tokens": r.output_tokens - before[1],
                "app.message_count": len(messages)})
            return message

    def _act(self, name, raw, seen):
        with trace.get_tracer("agent").start_as_current_span(f"execute_tool {name}") as span:
            span.set_attributes({"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": name})
            content(span, "app.tool.arguments", raw)
            result = super()._act(name, raw, seen)
            span.set_attribute("app.tool.result_chars", len(result))
            content(span, "app.tool.result", result)
            if result.startswith("错误"):
                span.set_status(Status(StatusCode.ERROR, redact(result[:200]) if RECORD_CONTENT else "工具报错"))
            return result
