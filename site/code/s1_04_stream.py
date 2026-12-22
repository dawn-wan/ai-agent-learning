"""1-4 课：流式输出，并测量首字延迟。"""
import time

from llm import MODEL, client


def stream_chat(messages, stats: dict):
    """逐段交出文字；结束后把统计信息写进 stats。"""
    start = time.perf_counter()
    stream = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        stream=True,
        stream_options={"include_usage": True},  # 让最后一个分片带上 usage
    )
    for chunk in stream:
        if chunk.usage:
            stats["output_tokens"] = chunk.usage.completion_tokens
        if not chunk.choices:  # 只带 usage 的分片没有 choices
            continue
        choice = chunk.choices[0]
        if choice.finish_reason:
            stats["finish_reason"] = choice.finish_reason
        if choice.delta.content:  # 开头和结尾的分片，内容可能是空的
            stats.setdefault("first_text", time.perf_counter() - start)
            yield choice.delta.content
    stats["total"] = time.perf_counter() - start


if __name__ == "__main__":
    stats = {}
    for piece in stream_chat([{"role": "user", "content": "用 150 字介绍一下杭州"}], stats):
        print(piece, end="", flush=True)
    print(f"\n\n首字 {stats.get('first_text', 0):.2f} 秒，全部 {stats['total']:.2f} 秒，"
          f"输出 {stats.get('output_tokens', '未知')} token，结束原因 {stats.get('finish_reason')}")
