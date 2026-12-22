"""7-5 课：给日志助手加上链路追踪。

python site/code/s7_05_trace.py --demo       用假模型演示，在终端里画出链路，不需要 API Key
python site/code/s7_05_trace.py "预支付接口大量超时，是什么问题？"    发送到本机的 Jaeger
"""
import sys

from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from s2_08_log_agent import SYSTEM, list_code, read_code, read_log, search_logs
from tracing import TracedAgent, setup

TOOLS = [search_logs, read_log, list_code, read_code]


def draw(spans) -> None:
    """把一段一段的记录还原成树。"""
    children = {}
    for s in spans:
        children.setdefault(s.parent.span_id if s.parent else None, []).append(s)

    def show(parent, depth):
        for s in sorted(children.get(parent, []), key=lambda s: s.start_time):
            a = s.attributes
            extra = f"输入 {a['gen_ai.usage.input_tokens']} 输出 {a['gen_ai.usage.output_tokens']}" if "gen_ai.usage.input_tokens" in a else ""
            print(f"{'  ' * depth}{'✗' if s.status.status_code.name == 'ERROR' else '·'} {s.name}  "
                  f"{(s.end_time - s.start_time) / 1e6:.1f} ms  {extra}")
            show(s.context.span_id, depth + 1)
    show(None, 0)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--demo":
        from fake_llm import FakeLLM
        exporter = InMemorySpanExporter()
        setup(exporter=exporter)
        llm = FakeLLM([("search_logs", {"keyword": "失败"})],
                      [("read_log", {"line": 73}), ("read_code", {"file": "没有这个文件.java"})],
                      [("read_code", {"file": "PaymentClient.java"})], "超时时间设置得太短")
        TracedAgent(SYSTEM, TOOLS, client=llm, model="fake").run("预支付超时")
        draw(exporter.get_finished_spans())
    else:
        provider = setup("log-agent")
        print(TracedAgent(SYSTEM, TOOLS).run(sys.argv[1]).text)
        provider.shutdown()  # 程序退出前，把没发完的记录发出去
        print("\n打开 http://localhost:16686 ，服务选择 log-agent，查看这条链路")
