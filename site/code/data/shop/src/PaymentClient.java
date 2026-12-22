package shop;

import java.math.BigDecimal;

public class PaymentClient {
    /** 渠道方文档：正常情况下 1 到 3 秒返回 */
    private static final int READ_TIMEOUT_MS = 500;

    private final HttpSender http;

    public PaymentClient(HttpSender http) {
        this.http = http;
    }

    public PrepayResult prepay(String orderId, BigDecimal amount) {
        return http.post("/prepay", new PrepayRequest(orderId, amount), READ_TIMEOUT_MS);
    }
}
