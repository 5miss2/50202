from decimal import Decimal
from typing import List, Dict, Any, Optional
from datetime import date
from models import Payment, Discount, SystemLog
from config import PAYMENT_METHODS, DISCOUNT_TYPES


class PaymentController:
    @staticmethod
    def get_payment_methods() -> Dict[str, str]:
        return PAYMENT_METHODS.copy()

    @staticmethod
    def create_payment(order_id: int, payment_method: str, amount: Decimal,
                       transaction_id: str = None, operator: str = None) -> int:
        if payment_method not in PAYMENT_METHODS:
            raise ValueError(f"不支持的支付方式: {payment_method}")
        
        if amount <= 0:
            raise ValueError("支付金额必须大于0")
        
        payment_data = {
            'order_id': order_id,
            'payment_method': payment_method,
            'amount': amount,
            'transaction_id': transaction_id,
            'operator': operator
        }
        
        payment_id = Payment.create(payment_data)
        
        SystemLog.log(
            log_type='payment',
            action='create',
            details=f"创建支付: 订单 {order_id}, 方式: {PAYMENT_METHODS[payment_method]}, 金额: {amount}",
            operator=operator
        )
        
        return payment_id

    @staticmethod
    def get_order_payments(order_id: int) -> List[Dict[str, Any]]:
        return Payment.get_by_order(order_id)

    @staticmethod
    def get_payments_by_date(start_date: date, end_date: date) -> List[Dict[str, Any]]:
        return Payment.get_by_date_range(start_date, end_date)

    @staticmethod
    def get_payment_summary_by_date(start_date: date, end_date: date) -> Dict[str, Decimal]:
        payments = Payment.get_by_date_range(start_date, end_date)
        
        summary = {method: Decimal('0.00') for method in PAYMENT_METHODS.keys()}
        
        for payment in payments:
            method = payment['payment_method']
            if method in summary:
                summary[method] += Decimal(str(payment['amount']))
        
        return summary


class DiscountController:
    @staticmethod
    def get_discount_types() -> Dict[str, str]:
        return DISCOUNT_TYPES.copy()

    @staticmethod
    def add_discount(discount_data: Dict[str, Any], operator: str = None) -> int:
        if not discount_data.get('name'):
            raise ValueError("优惠名称不能为空")
        
        if not discount_data.get('type'):
            raise ValueError("优惠类型不能为空")
        
        if discount_data['type'] not in DISCOUNT_TYPES:
            raise ValueError(f"不支持的优惠类型: {discount_data['type']}")
        
        if not discount_data.get('value'):
            raise ValueError("优惠值不能为空")
        
        discount_data.setdefault('is_active', True)
        discount_data.setdefault('min_amount', Decimal('0.00'))
        
        discount_id = Discount.create(discount_data)
        
        SystemLog.log(
            log_type='discount',
            action='add',
            details=f"新增优惠: {discount_data['name']}",
            operator=operator
        )
        
        return discount_id

    @staticmethod
    def update_discount(discount_id: int, discount_data: Dict[str, Any], operator: str = None) -> bool:
        discount = Discount.get_by_id(discount_id)
        if not discount:
            raise ValueError(f"优惠不存在: {discount_id}")
        
        result = Discount.update(discount_id, discount_data)
        
        if result:
            SystemLog.log(
                log_type='discount',
                action='update',
                details=f"修改优惠: {discount['name']}",
                operator=operator
            )
        
        return result

    @staticmethod
    def delete_discount(discount_id: int, operator: str = None) -> bool:
        discount = Discount.get_by_id(discount_id)
        if not discount:
            raise ValueError(f"优惠不存在: {discount_id}")
        
        result = Discount.delete(discount_id)
        
        if result:
            SystemLog.log(
                log_type='discount',
                action='delete',
                details=f"删除优惠: {discount['name']}",
                operator=operator
            )
        
        return result

    @staticmethod
    def get_active_discounts() -> List[Dict[str, Any]]:
        return Discount.get_active()

    @staticmethod
    def get_all_discounts() -> List[Dict[str, Any]]:
        return Discount.get_all()

    @staticmethod
    def get_discount(discount_id: int) -> Optional[Dict[str, Any]]:
        return Discount.get_by_id(discount_id)

    @staticmethod
    def calculate(discount_id: int, subtotal: Decimal) -> Decimal:
        return Discount.calculate_discount(discount_id, subtotal)
