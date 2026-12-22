package demo;

import java.util.List;
import java.util.Map;

import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** 9-5 课：建议和执行是两个独立的接口。前者调用模型，后者只接受人的操作。 */
@RestController
@RequestMapping("/expenses/{id}")
public class ApprovalController {
    record Decision(long suggestionId, boolean approve) {}

    private final ApprovalService service;

    ApprovalController(ApprovalService service) {
        this.service = service;
    }

    @PostMapping("/suggestion")
    ApprovalService.Suggestion suggest(@PathVariable int id, @RequestHeader("X-User") String user) {
        return service.suggest(id, user);
    }

    @PostMapping("/decision")
    Map<String, String> decide(@PathVariable int id, @RequestBody Decision d, @RequestHeader("X-User") String user) {
        service.decide(id, d.suggestionId(), d.approve(), user);
        return Map.of("status", d.approve() ? "已同意" : "已驳回");
    }

    @GetMapping("/audit")
    List<Map<String, Object>> audit(@PathVariable int id) {
        return service.history(id);
    }

    @ExceptionHandler({IllegalStateException.class, IllegalArgumentException.class})
    ProblemDetail conflict(RuntimeException e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.CONFLICT, e.getMessage());
    }
}
