"""1-6 课练习的参考答案：报销单提取，并用代码核对金额。"""
from pydantic import BaseModel, Field, model_validator

from jsonout import BadOutput, ask_json


class Item(BaseModel):
    name: str
    amount: float = Field(gt=0)


class Expense(BaseModel):
    items: list[Item] = Field(min_length=1)
    total: float = Field(description="原文写明的合计金额；原文没写就填各项之和")

    @model_validator(mode="after")
    def total_must_match(self):
        real = sum(i.amount for i in self.items)
        if abs(real - self.total) > 0.01:
            raise ValueError(f"明细之和是 {real:.2f}，合计却是 {self.total:.2f}，请检查是否漏了明细")
        return self


if __name__ == "__main__":
    for text in [
        "上周出差：高铁 553 元，酒店两晚共 760，打车 48.5，一共 1361.5",
        "午饭 30，咖啡 20，合计 80",  # 原文自己就算错了，应该被拦下来交给人处理
    ]:
        try:
            print(ask_json("从文字中提取报销明细，金额必须忠于原文，不要为了凑数而修改。", text, Expense))
        except BadOutput as e:
            print("需要人工处理：", e)
