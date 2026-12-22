"""4-6 课：带出处的回答。

python site/code/s4_06_cite.py --offline     用编好的回答演示核对过程，不需要 API Key
python site/code/s4_06_cite.py "密钥换了以后旧的还能用吗？"
"""
import sys

from citations import Answer, Claim, answer_with_sources, check
from hybrid import Retriever, load_chunks


def offline() -> None:
    chunks = [c for c in load_chunks() if c.heading.endswith("轮换签名密钥")]
    answer = Answer(answerable=True, missing=None, claims=[
        Claim(text="旧密钥 24 小时内仍然有效。", source=1, quote="旧密钥在 24 小时内仍然有效"),
        Claim(text="可以联系客服延长到 7 天。", source=1, quote="联系客服可延长至 7 天"),  # 编造的
        Claim(text="新密钥立即生效。", source=3, quote="新密钥立即生效"),  # 来源编号不对
    ])
    good, problems = check(answer, chunks)
    print("保留：", [c.text for c in good])
    print("删掉：", *problems, sep="\n  ")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--offline":
        offline()
    else:
        retriever = Retriever(load_chunks(), embed=None)  # 配置了 EMBED_* 就可以去掉 embed=None
        result = answer_with_sources(sys.argv[1], retriever.search(sys.argv[1]))
        print(result.text)
        for i, s in enumerate(result.sources, 1):
            print(f"  [{i}] {s}")
        for p in result.problems:
            print(f"  （已删除）{p}")
