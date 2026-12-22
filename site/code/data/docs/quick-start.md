---
title: 快速开始
visibility: public
---
# 快速开始

青鸟是一个定时任务平台。你编写任务，青鸟负责按时触发、失败重试和记录日志。

## 创建第一个任务

任务是一个普通的 HTTP 接口。青鸟到点后向它发送 POST 请求，返回 2xx 就算成功。

```json
{
  "name": "daily-report",
  "cron": "0 8 * * *",
  "url": "https://example.com/jobs/daily-report",
  "timeout_seconds": 60
}
```

把上面的内容保存为 `job.json`，然后运行 `bluebird apply job.json`。任务名在一个项目里不能重复，创建之后不能修改。

## 查看运行结果

运行 `bluebird runs daily-report`，会列出最近 20 次运行的开始时间、耗时和状态。要看某一次的完整日志，运行 `bluebird logs <运行编号>`。日志保留 30 天，过期自动删除。

## 暂停和恢复

运行 `bluebird pause daily-report` 可以暂停任务。暂停期间错过的触发不会补跑。恢复使用 `bluebird resume daily-report`，从下一个触发时间开始执行。
