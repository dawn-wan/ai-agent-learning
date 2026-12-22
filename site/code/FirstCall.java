import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

public class FirstCall {
    public static void main(String[] args) throws Exception {
        String baseUrl = System.getenv("LLM_BASE_URL").replaceAll("/+$", "");
        // 真实项目请用 Jackson 之类的库生成 JSON，不要手工拼接
        String body = "{\"model\":\"" + System.getenv("LLM_MODEL") + "\","
                + "\"messages\":[{\"role\":\"user\",\"content\":\"用一句话解释什么是接口\"}]}";

        HttpRequest request = HttpRequest.newBuilder(URI.create(baseUrl + "/chat/completions"))
                .timeout(Duration.ofSeconds(120))   // 大模型很慢，超时要比普通接口长得多
                .header("Content-Type", "application/json")
                .header("Authorization", "Bearer " + System.getenv("LLM_API_KEY"))
                .POST(HttpRequest.BodyPublishers.ofString(body))
                .build();

        HttpResponse<String> response = HttpClient.newHttpClient()
                .send(request, HttpResponse.BodyHandlers.ofString());
        System.out.println(response.statusCode());
        System.out.println(response.body());
    }
}
