package demo;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

/** 模型地址故意填错：检查模型不可用时，审批流程仍然安全。不需要 API Key。 */
@SpringBootTest(properties = {"LLM_BASE_URL=http://127.0.0.1:1", "LLM_API_KEY=test", "LLM_MODEL=test",
        "spring.ai.openai.max-retries=0"})
class ApprovalServiceTest {
    @Autowired
    ApprovalService service;

    @Test
    void 超标的单据由规则拦下() {
        var s = service.suggest(2, "boss");
        assertEquals("建议驳回", s.decision());
        assertTrue(s.reasons().get(0).contains("最多 1000 元"));
    }

    @Test
    void 模型不可用时不会建议通过() {
        assertEquals("需要人工核实", service.suggest(1, "boss").decision());
    }

    @Test
    void 不能审批自己的单据() {
        long s = service.suggest(4, "boss").id();
        assertThrows(IllegalStateException.class, () -> service.decide(4, s, true, "dave"));
    }

    @Test
    void 同一张单据只能处理一次_并留下记录() {
        long s = service.suggest(3, "boss").id();
        service.decide(3, s, false, "boss");
        assertThrows(IllegalStateException.class, () -> service.decide(3, s, true, "boss"));
        var history = service.history(3);
        assertEquals("驳回", history.get(history.size() - 1).get("ACTION"));
    }
}
