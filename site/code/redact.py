"""脱敏：把手机号、邮箱、密钥等内容替换掉，再写进日志或发给外部。"""
import re

RULES = [
    ("密钥", re.compile(r"\b(?:sk|pk|ghp|gho|xox[abp]|AKIA)[-_A-Za-z0-9]{12,}")),
    ("令牌", re.compile(r"(?i)(?<=bearer )[-._~+/A-Za-z0-9]{12,}=*")),
    ("密码", re.compile(r"(?i)(?<=password[=:])\s*[^\s,;\"'}]+|(?<=密码[：:是])\s*[^\s，。；]+")),
    ("邮箱", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("身份证", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")),
    ("银行卡", re.compile(r"(?<!\d)\d{16,19}(?!\d)")),
    ("手机号", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
]


def redact(text: str) -> str:
    for name, pattern in RULES:  # 顺序有讲究：先处理更长、更具体的
        text = pattern.sub(f"[{name}]", text)
    return text
