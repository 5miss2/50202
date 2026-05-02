from decimal import Decimal
from typing import List, Dict, Any, Optional
from datetime import date
from models import (
    SaleOrder, SaleOrderItem, Discount, Product,
    SystemLog
)


class SaleController:
    def __init__(self):
        self.current_cart: List[Dict[str, Any]] = []
        self.current_discount: Optional[Dict[str, Any]] = None

    def add_to_cart(self, product: Dict[str, Any], quantity: int = 1) -> Dict[str, Any]:
        if not product:
            raise ValueError("商品不能为空")
        
        if quantity <= 0:
            raise ValueError("数量必须大于0")
        
        if product['stock'] < quantity:
            raise ValueError(f"库存不足: 当前库存 {product['stock']}")
        
        for item in self.current_cart:
            if item['product_id'] == product['id']:
                new_quantity = item['quantity'] + quantity
                if product['stock'] < new_quantity:
                    raise ValueError(f"库存不足: 当前库存 {product['stock']}")
                item['quantity'] = new_quantity
                item['subtotal'] = item['quantity'] * item['unit_price']
                return item
        
        cart_item = {
            'product_id': product['id'],
            'product_name': product['name'],
            'barcode': product.get('barcode'),
            'unit': product.get('unit', '个'),
            'quantity': quantity,
            'unit_price': Decimal(str(product['selling_price'])),
            'cost_price': Decimal(str(product['purchase_price'])),
            'subtotal': quantity * Decimal(str(product['selling_price']))
        }
        self.current_cart.append(cart_item)
        return cart_item

    def remove_from_cart(self, product_id: int):
        self.current_cart = [item for item in self.current_cart if item['product_id'] != product_id]

    def update_cart_item_quantity(self, product_id: int, quantity: int):
        if quantity <= 0:
            self.remove_from_cart(product_id)
            return
        
        product = Product.get_by_id(product_id)
        if not product:
            raise ValueError("商品不存在")
        
        if product['stock'] < quantity:
            raise ValueError(f"库存不足: 当前库存 {product['stock']}")
        
        for item in self.current_cart:
            if item['product_id'] == product_id:
                item['quantity'] = quantity
                item['subtotal'] = quantity * item['unit_price']
                return
        
        raise ValueError("商品不在购物车中")

    def clear_cart(self):
        self.current_cart = []
        self.current_discount = None

    def get_cart_subtotal(self) -> Decimal:
        return sum(item['subtotal'] for item in self.current_cart)

    def get_cart_items(self) -> List[Dict[str, Any]]:
        return self.current_cart.copy()

    def set_discount(self, discount_id: int = None, discount_data: Dict[str, Any] = None):
        if discount_id:
            discount = Discount.get_by_id(discount_id)
            if not discount or not discount['is_active']:
                raise ValueError("优惠不存在或已失效")
            self.current_discount = discount
        elif discount_data:
            self.current_discount = discount_data
        else:
            self.current_discount = None

    def calculate_discount_amount(self) -> Decimal:
        if not self.current_discount:
            return Decimal('0.00')
        
        subtotal = self.get_cart_subtotal()
        discount_type = self.current_discount.get('type')
        discount_value = Decimal(str(self.current_discount.get('value', 0)))
        min_amount = Decimal(str(self.current_discount.get('min_amount', 0)))
        
        if subtotal < min_amount:
            return Decimal('0.00')
        
        if discount_type == 'percentage':
            return subtotal * discount_value / Decimal('100')
        elif discount_type in ['fixed', 'coupon']:
            return min(discount_value, subtotal)
        
        return Decimal('0.00')

    def get_cart_total(self) -> Dict[str, Any]:
        subtotal = self.get_cart_subtotal()
        discount_amount = self.calculate_discount_amount()
        total_amount = subtotal - discount_amount
        
        return {
            'items_count': len(self.current_cart),
            'total_quantity': sum(item['quantity'] for item in self.current_cart),
            'subtotal': subtotal,
            'discount_amount': discount_amount,
            'discount': self.current_discount,
            'total_amount': total_amount
        }

    def checkout(self, payments: List[Dict[str, Any]], customer_name: str = None,
                 customer_phone: str = None, operator: str = None, remark: str = None) -> Dict[str, Any]:
        if not self.current_cart:
            raise ValueError("购物车为空")
        
        cart_summary = self.get_cart_total()
        
        total_paid = sum(Decimal(str(p['amount'])) for p in payments)
        if total_paid < cart_summary['total_amount']:
            raise ValueError("支付金额不足")
        
        order_data = {
            'customer_name': customer_name,
            'customer_phone': customer_phone,
            'subtotal': cart_summary['subtotal'],
            'discount_amount': cart_summary['discount_amount'],
            'discount_id': self.current_discount['id'] if self.current_discount and 'id' in self.current_discount else None,
            'total_amount': cart_summary['total_amount'],
            'operator': operator,
            'remark': remark,
            'status': 'completed'
        }
        
        order = SaleOrder.create_order(
            order_data=order_data,
            items=self.current_cart,
            payments=payments
        )
        
        SystemLog.log(
            log_type='sale',
            action='checkout',
            details=f"完成销售订单: {order['order_no']}, 金额: {order['total_amount']}",
            operator=operator
        )
        
        self.clear_cart()
        
        return order

    @staticmethod
    def get_order(order_id: int = None, order_no: str = None) -> Optional[Dict[str, Any]]:
        if order_id:
            order = SaleOrder.get_by_id(order_id)
        elif order_no:
            order = SaleOrder.get_by_order_no(order_no)
        else:
            return None
        
        if order:
            order['items'] = SaleOrderItem.get_by_order(order['id'])
        return order

    @staticmethod
    def get_orders_by_date(start_date: date, end_date: date) -> List[Dict[str, Any]]:
        return SaleOrder.get_by_date_range(start_date, end_date)

    @staticmethod
    def get_today_orders() -> List[Dict[str, Any]]:
        today = date.today()
        return SaleOrder.get_by_date_range(today, today)

    @staticmethod
    def void_order(order_id: int, operator: str = None) -> bool:
        order = SaleOrder.get_by_id(order_id)
        if not order:
            raise ValueError("订单不存在")
        
        if order['settlement_id']:
            raise ValueError("订单已扎账，无法作废")
        
        items = SaleOrderItem.get_by_order(order_id)
        for item in items:
            product = Product.get_by_id(item['product_id'])
            if product:
                InventoryRecord.add_stock(
                    product_id=item['product_id'],
                    quantity=item['quantity'],
                    operator=operator,
                    remark=f"订单作废退回: {order['order_no']}"
                )
        
        result = SaleOrder.update(order_id, {'status': 'voided'})
        
        if result:
            SystemLog.log(
                log_type='sale',
                action='void',
                details=f"作废订单: {order['order_no']}",
                operator=operator
            )
        
        return result
