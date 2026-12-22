package shop;

public class OrderService {
    private final OrderRepository orders;
    private final PaymentClient payment;

    public OrderService(OrderRepository orders, PaymentClient payment) {
        this.orders = orders;
        this.payment = payment;
    }

    /** 客户端超时后会用同一个 requestId 重试 */
    public Order create(CreateOrderRequest request) {
        Order order = Order.from(request);
        orders.insert(order);
        payment.prepay(order.getId(), order.getAmount());
        return order;
    }
}
