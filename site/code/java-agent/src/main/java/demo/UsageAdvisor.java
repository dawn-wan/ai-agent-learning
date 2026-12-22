package demo;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.ai.chat.client.ChatClientRequest;
import org.springframework.ai.chat.client.ChatClientResponse;
import org.springframework.ai.chat.client.advisor.api.CallAdvisor;
import org.springframework.ai.chat.client.advisor.api.CallAdvisorChain;

/** Advisor 就是模型调用的过滤器：前后都能插入逻辑。这里记录用时和用量，不记录对话内容。 */
public class UsageAdvisor implements CallAdvisor {
    private static final Logger log = LoggerFactory.getLogger(UsageAdvisor.class);

    @Override
    public ChatClientResponse adviseCall(ChatClientRequest request, CallAdvisorChain chain) {
        long start = System.nanoTime();
        ChatClientResponse response = chain.nextCall(request);
        var chat = response.chatResponse();
        if (chat != null) {
            var usage = chat.getMetadata().getUsage();
            log.info("模型调用：{} 毫秒，输入 {}，输出 {} token",
                    (System.nanoTime() - start) / 1_000_000, usage.getPromptTokens(), usage.getCompletionTokens());
        }
        return response;
    }

    @Override
    public String getName() {
        return "usage";
    }

    @Override
    public int getOrder() {
        return 0;
    }
}
