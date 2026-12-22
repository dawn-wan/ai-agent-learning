package shop;

import java.util.List;

public class InventoryService {
    private final StockRepository stock;

    public InventoryService(StockRepository stock) {
        this.stock = stock;
    }

    /** 下单时逐个锁定商品库存 */
    @Transactional
    public void lockAll(List<OrderItem> items) {
        for (OrderItem item : items) {
            stock.selectForUpdate(item.getSku());
            stock.addLocked(item.getSku(), item.getQty());
        }
    }

    /** 秒杀扣库存 */
    public boolean deduct(String sku, int qty) {
        int available = stock.getAvailable(sku);
        if (available < qty) {
            return false;
        }
        stock.setAvailable(sku, available - qty);
        return true;
    }
}
