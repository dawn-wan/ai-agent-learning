package shop;

import java.math.BigDecimal;
import java.math.RoundingMode;

public class CouponService {
    private final CouponRepository repository;

    public CouponService(CouponRepository repository) {
        this.repository = repository;
    }

    /** 使用优惠券，返回优惠后的金额 */
    public BigDecimal apply(String code, BigDecimal amount) {
        Coupon coupon = repository.findByCode(code);
        BigDecimal discount = coupon.getDiscount();
        return amount.subtract(discount).setScale(2, RoundingMode.HALF_UP);
    }

    /** 把优惠平摊到每件商品 */
    public BigDecimal share(BigDecimal discount, int itemCount) {
        return discount.divide(BigDecimal.valueOf(itemCount));
    }
}
