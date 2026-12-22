package demo;

import java.util.List;
import java.util.Map;

import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.model.tool.ToolCallDecisions;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

/** 9-2 课：对话、工具和结构化输出。 */
@RestController
public class ChatController {
    record Question(String text) {}
    record Reply(String text, List<String> waitingForConfirmation) {}

    /** 让模型按这个结构返回，相当于 1-6 课的 Pydantic 类。 */
    record Ticket(String summary, String category, boolean urgent, List<String> orderIds) {}

    private final ChatClient chat;
    private final OrderTools tools;

    ChatController(ChatClient.Builder builder, OrderTools tools) {
        this.chat = builder.defaultSystem("你是电商客服，查到事实后再回答，不超过 100 字。")
                .defaultAdvisors(new UsageAdvisor()).build();
        this.tools = tools;
    }

    @PostMapping("/chat")
    Reply chat(@RequestBody Question question, @RequestHeader("X-User") String user) {
        // 示例用请求头代替登录。真实项目从 Spring Security 里取，绝不能相信前端传来的用户名
        ChatResponse response = chat.prompt().user(question.text())
                .tools(tools)
                .toolContext(Map.of("user", user))
                .call().chatResponse();
        if (ToolCallDecisions.isAwaitingDecision(response)) {  // 模型想用需要确认的工具，框架没有执行它
            var calls = response.getResult().getOutput().getToolCalls();
            return new Reply("以下操作需要您确认", calls.stream().map(c -> c.name() + " " + c.arguments()).toList());
        }
        return new Reply(response.getResult().getOutput().getText(), List.of());
    }

    @PostMapping("/ticket")
    Ticket ticket(@RequestBody Question question) {
        return chat.prompt()
                .system("把用户的留言整理成工单。category 只能是：退款、物流、质量、其他。")
                .user(question.text())
                .call().entity(Ticket.class);
    }
}
