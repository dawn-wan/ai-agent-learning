"""4-1 课：最简单的“检索”，就是不检索，把资料全部放进提示词。"""
from pathlib import Path

from llm import MODEL, client
from tokens import estimate

DOCS = Path(__file__).parent / "data/docs"
QUESTION = "青鸟平台的签名密钥轮换之后，旧密钥还能用多久？"

RULES = """只根据 <资料> 回答，不要使用资料之外的知识。
资料里没有答案时，直接说“资料里没有提到”。"""


def ask(system: str, question: str) -> None:
    response = client.chat.completions.create(model=MODEL, messages=[
        {"role": "system", "content": system}, {"role": "user", "content": question}])
    print(f"  {response.choices[0].message.content}\n  （输入 {response.usage.prompt_tokens} token）")


docs = [p.read_text(encoding="utf-8") for p in sorted(DOCS.glob("*.md")) if "visibility: public" in p.read_text(encoding="utf-8")]
everything = "\n\n".join(docs)
print(f"{len(docs)} 篇公开文档，约 {estimate(everything)} token")

print("\n没有资料，直接问：")
ask("你是青鸟平台的客服。", QUESTION)
print("\n把全部文档放进提示词：")
ask(f"你是青鸟平台的客服。{RULES}\n<资料>\n{everything}\n</资料>", QUESTION)
print("\n问一个资料里没有的问题：")
ask(f"你是青鸟平台的客服。{RULES}\n<资料>\n{everything}\n</资料>", "青鸟平台一个月多少钱？")
