"""5-2 课：五种工作流，每种十来行。运行：python site/code/s5_02_patterns.py [编号]"""
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Literal

from pydantic import BaseModel, Field

from jsonout import ask_json
from llm import MODEL, client


def ask(system: str, user: str) -> str:
    response = client.chat.completions.create(model=MODEL, messages=[
        {"role": "system", "content": system}, {"role": "user", "content": user}])
    return response.choices[0].message.content or ""


# 1. 串联：上一步的输出是下一步的输入，中间用代码把关
def chain(topic: str) -> str:
    outline = ask("为一篇短文写提纲，只写 3 个要点，每行一个，不要别的内容。", topic)
    points = [line for line in outline.splitlines() if line.strip()]
    if not 2 <= len(points) <= 5:  # 不合格就停在这里，不让错误流到下一步
        raise ValueError(f"提纲不合格：{outline!r}")
    return ask("根据提纲写一篇 150 字的短文。", f"主题：{topic}\n提纲：\n" + "\n".join(points))


# 2. 路由：先分类，再交给专门的处理流程
class Route(BaseModel):
    kind: Literal["退款", "技术", "闲聊"]


HANDLERS: dict[str, Callable[[str], str]] = {
    "退款": lambda t: ask("你是退款专员。先问清订单号和原因，不要承诺结果。", t),
    "技术": lambda t: ask("你是技术支持。给出一个最可能的原因和检查步骤。", t),
    "闲聊": lambda t: "您好，我可以帮您处理退款和技术问题。",  # 简单的情况不必用模型
}


def route(text: str) -> str:
    kind = ask_json("判断用户消息属于哪一类。", text, Route).kind
    return f"[{kind}] {HANDLERS[kind](text)}"


# 3. 并行：互不依赖的部分同时做，最后由代码合并
def parallel(code: str) -> str:
    views = {"安全": "只检查安全漏洞", "性能": "只检查性能问题", "可读性": "只检查命名和结构"}
    with ThreadPoolExecutor() as pool:
        results = pool.map(lambda v: ask(f"你是代码审查员，{v}。没有问题就回答“无”。不超过 80 字。", code), views.values())
    return "\n".join(f"{name}：{r}" for name, r in zip(views, results))


# 4. 调度者和执行者：拆成几个子任务、拆成什么，由模型临时决定
class Plan(BaseModel):
    subtasks: list[str] = Field(min_length=1, max_length=4)


def orchestrate(goal: str) -> str:
    plan = ask_json("把目标拆成 2 到 4 个互不依赖的子任务，每个都要能独立完成。", goal, Plan).subtasks
    with ThreadPoolExecutor() as pool:
        parts = list(pool.map(lambda t: ask("完成这个子任务，不超过 100 字。", f"总目标：{goal}\n子任务：{t}"), plan))
    material = "\n\n".join(f"【{t}】\n{p}" for t, p in zip(plan, parts))
    return ask("把各部分整合成一份连贯的答复，去掉重复，指出互相矛盾的地方。", f"目标：{goal}\n\n{material}")


# 5. 生成和评审：一个写，一个挑毛病，直到合格或者达到次数上限
class Review(BaseModel):
    ok: bool
    problems: list[str]


def refine(task: str, rounds: int = 3) -> str:
    draft = ask("完成写作任务，只输出正文。", task)
    for i in range(rounds):
        review = ask_json("你是严格的编辑。逐条对照任务要求检查，全部满足才填 ok=true，不要提要求之外的意见。",
                          f"任务：{task}\n\n稿件：\n{draft}", Review)
        print(f"  第 {i + 1} 次评审：{'通过' if review.ok else review.problems}")
        if review.ok:
            break
        draft = ask("根据意见修改稿件，只输出正文。", f"任务：{task}\n\n稿件：\n{draft}\n\n意见：{review.problems}")
    return draft


DEMOS = {
    "1": ("串联", lambda: chain("为什么要写单元测试")),
    "2": ("路由", lambda: route("App 一打开就闪退")),
    "3": ("并行", lambda: parallel('String sql = "select * from user where name = \'" + name + "\'";')),
    "4": ("调度者和执行者", lambda: orchestrate("帮一个 5 人小团队制定从零开始写自动化测试的计划")),
    "5": ("生成和评审", lambda: refine("写一条请假短信：明天上午、去医院、不超过 40 字、语气礼貌、写明谁来接手工作")),
}

if __name__ == "__main__":
    for key in sys.argv[1:] or DEMOS:
        name, run = DEMOS[key]
        print(f"\n===== {key}. {name} =====\n{run()}")
