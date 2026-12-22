"""4-2 课：看看向量擅长什么、不擅长什么。需要先配置 EMBED_*。"""
from embed import embed
from s4_02_answer import top_k

GROUPS = {
    "说法不同，意思相同": ("任务老是晚 8 个小时才跑", [
        "所有任务默认使用 UTC 时区，需要北京时间请设置 timezone",
        "日志保留 30 天，过期自动删除",
        "每个项目至少要有一名管理员"]),
    "否定：哪一句才是能退的": ("可以退款的商品", [
        "本商品支持七天无理由退款", "本商品不支持退款", "本商品包邮"]),
    "编号：只差一个数字": ("BB-4031 是什么错误", [
        "BB-4013：签名校验失败", "BB-4031：没有操作权限", "BB-4001：时间表达式不合法"]),
}

for title, (query, texts) in GROUPS.items():
    first, *rest = embed([query, *texts])
    print(f"\n【{title}】{query}")
    for text, score in top_k(first, dict(zip(texts, rest)), len(texts)):
        print(f"  {score:.3f}  {text}")
print(f"\n每个向量有 {len(first)} 个数字")
