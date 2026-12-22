"""3-3 课：同样的内容，换个顺序，缓存命中就差很多。会消耗约两万 token。"""
import time
import uuid

from llm import MODEL, client

# 一份足够长的固定说明。太短的内容厂商不会缓存
RULES = "你是客服助手，严格遵守下面的规定，回答不超过 20 个字。\n" + "\n".join(
    f"规定 {i}：编号为 {i} 的商品，退货期限是 {i % 30 + 1} 天，运费由{'买家' if i % 2 else '卖家'}承担。" for i in range(1, 121))
QUESTIONS = ["商品 7 的退货期限？", "商品 20 的运费谁出？", "商品 66 的退货期限？"]


def cached_tokens(usage) -> int:
    """各家的字段名不一样。都没有时返回 0。"""
    details = getattr(usage, "prompt_tokens_details", None)
    return (getattr(details, "cached_tokens", None)          # OpenAI、阿里云百炼等
            or getattr(usage, "prompt_cache_hit_tokens", None)  # DeepSeek
            or 0)


def run(name: str, build) -> None:
    print(f"\n{name}")
    for q in QUESTIONS:
        usage = client.chat.completions.create(model=MODEL, messages=build(q)).usage
        hit = cached_tokens(usage)
        print(f"  输入 {usage.prompt_tokens}，命中缓存 {hit}（{hit / usage.prompt_tokens:.0%}）")
        time.sleep(2)  # 缓存写入需要一点时间


# 加一个随机编号，避免命中上一次运行留下的缓存
run_a, run_b = uuid.uuid4().hex, uuid.uuid4().hex
run("时间放在最前面：每次开头都不同", lambda q: [
    {"role": "system", "content": f"现在是 {time.time()}\n{run_a}\n{RULES}"},
    {"role": "user", "content": q}])
run("固定内容在前，变化的放最后", lambda q: [
    {"role": "system", "content": f"{run_b}\n{RULES}"},
    {"role": "user", "content": f"现在是 {time.time()}\n{q}"}])
