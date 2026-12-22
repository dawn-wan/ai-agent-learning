import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/**
 * 9-4 课：JDK 8 的老系统调用 Agent 服务。只用 JDK 自带的类。
 * 真实项目可以换成 RestTemplate 或 OkHttp，并用 Jackson 解析，要点相同：短超时、有限重试、失败时降级。
 */
public class LegacyAgentClient {
    private final String url;
    private final String key;
    private int failures;          // 连续失败次数
    private long closedUntil;      // 熔断截止时间

    public LegacyAgentClient(String url, String key) {
        this.url = url;
        this.key = key;
    }

    /** 返回服务给出的 JSON；服务不可用时返回 null，调用方按“没有 AI 建议”继续走原来的流程。 */
    public String classify(String text) {
        synchronized (this) {
            if (System.currentTimeMillis() < closedUntil) {
                return null;      // 熔断期间不再等待
            }
        }
        String requestId = UUID.randomUUID().toString();  // 重试时用同一个编号，服务端据此去重
        for (int attempt = 1; attempt <= 2; attempt++) {
            try {
                String result = post(text, requestId);
                synchronized (this) {
                    failures = 0;
                }
                return result;
            } catch (ClientError e) {
                System.err.println("请求有误，不重试：" + e.getMessage());
                return null;
            } catch (IOException e) {
                System.err.println("第 " + attempt + " 次失败：" + e);
            }
        }
        synchronized (this) {
            if (++failures >= 3) {
                closedUntil = System.currentTimeMillis() + 30000;
            }
        }
        return null;
    }

    private String post(String text, String requestId) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(2000);
            c.setReadTimeout(20000);  // 模型比普通接口慢，但也不能无限等
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            c.setRequestProperty("X-Service-Key", key);
            c.setRequestProperty("X-Request-Id", requestId);
            try (OutputStream out = c.getOutputStream()) {
                out.write(("{\"text\":" + quote(text) + "}").getBytes(StandardCharsets.UTF_8));
            }
            int status = c.getResponseCode();
            String body = read(status < 400 ? c.getInputStream() : c.getErrorStream());
            if (status >= 400 && status < 500 && status != 429) {
                throw new ClientError(status + " " + body);
            }
            if (status >= 400) {
                throw new IOException("状态码 " + status);
            }
            return body;
        } finally {
            c.disconnect();
        }
    }

    private static class ClientError extends RuntimeException {
        ClientError(String message) {
            super(message);
        }
    }

    private static String read(InputStream in) throws IOException {
        if (in == null) {
            return "";
        }
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buffer = new byte[4096];
        for (int n; (n = in.read(buffer)) > 0; ) {
            out.write(buffer, 0, n);
        }
        return new String(out.toByteArray(), StandardCharsets.UTF_8);
    }

    /** 把字符串变成 JSON 字面量。不转义就直接拼接，一个引号就能让请求出错，甚至被注入字段。 */
    static String quote(String s) {
        StringBuilder b = new StringBuilder("\"");
        for (char ch : s.toCharArray()) {
            if (ch == '"' || ch == '\\') {
                b.append('\\').append(ch);
            } else if (ch < 0x20) {
                b.append(String.format("\\u%04x", (int) ch));
            } else {
                b.append(ch);
            }
        }
        return b.append('"').toString();
    }

    public static void main(String[] args) {
        String key = System.getenv("SERVICE_KEY");
        LegacyAgentClient client = new LegacyAgentClient("http://127.0.0.1:8001/v1/classify", key == null ? "" : key);
        String result = client.classify(args.length > 0 ? args[0] : "收到的键盘有划痕，我要\"退款\"！\n订单 A1024");
        System.out.println(result == null ? "没有 AI 建议，按原流程人工分类" : result);
    }
}
