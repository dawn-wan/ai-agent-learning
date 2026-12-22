package demo;

import java.util.Map;

import org.springframework.ai.chat.model.ToolContext;
import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;
import org.springframework.stereotype.Component;

/** 9-2 课：把普通的 Service 方法变成工具。 */
@Component
public class OrderTools {
    record Order(String id, String owner, String status, String sku) {}

    private static final Map<String, Order> ORDERS = Map.of(
            "A1024", new Order("A1024", "alice", "待发货", "KB-01"),
            "A1025", new Order("A1025", "bob", "已发货", "MS-02"));

    @Tool(description = "查询一个订单的状态和商品。只能查到当前用户自己的订单。")
    public Order queryOrder(@ToolParam(description = "订单号，形如 A1024") String orderId, ToolContext context) {
        // ToolContext 由代码填写，不会出现在给模型的工具说明里，相当于 8-2 课的闭包
        Order order = ORDERS.get(orderId);
        if (order == null || !order.owner().equals(context.getContext().get("user"))) {
            throw new IllegalArgumentException("没有这个订单，请和用户核对订单号");  // 消息会返回给模型
        }
        return order;
    }

    @Tool(description = "取消一个待发货的订单，不能恢复。", requiresConfirmation = true)
    public String cancelOrder(@ToolParam(description = "订单号") String orderId, ToolContext context) {
        queryOrder(orderId, context);  // 复用归属检查
        return orderId + " 已取消";
    }
}
