package demo;

import java.util.List;

import org.springframework.ai.mcp.annotation.McpTool;
import org.springframework.ai.mcp.annotation.McpToolParam;
import org.springframework.stereotype.Component;

/** 9-3 课：这些方法会自动通过 http://127.0.0.1:8080/mcp 开放给支持 MCP 的客户端。 */
@Component
public class JobMcpTools {
    public record Job(String name, String schedule, String lastRun) {}

    private static final List<Job> JOBS = List.of(
            new Job("daily-report", "0 9 * * *", "失败 BB-5002"),
            new Job("sync-stock", "*/10 * * * *", "成功"));

    @McpTool(name = "list_jobs", description = "列出全部定时任务，以及最近一次运行的结果。",
            annotations = @McpTool.McpAnnotations(readOnlyHint = true, destructiveHint = false))
    public List<Job> listJobs() {
        return JOBS;
    }

    @McpTool(name = "job_detail", description = "查看一个任务。",
            annotations = @McpTool.McpAnnotations(readOnlyHint = true, destructiveHint = false))
    public Job jobDetail(@McpToolParam(description = "任务名，例如 daily-report") String name) {
        return JOBS.stream().filter(j -> j.name().equals(name)).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("没有这个任务，请先用 list_jobs 查看"));
    }
}
