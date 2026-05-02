from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List, Dict, Any
from models.database import get_db
from config import DATETIME_FORMAT, DATE_FORMAT


class BaseModel:
    table_name: str = ""
    primary_key: str = "id"

    @classmethod
    def _row_to_dict(cls, row) -> Dict[str, Any]:
        if row is None:
            return None
        return dict(row)

    @classmethod
    def get_by_id(cls, record_id: int) -> Optional[Dict[str, Any]]:
        db = get_db()
        row = db.fetchone(f"SELECT * FROM {cls.table_name} WHERE {cls.primary_key} = ?", (record_id,))
        return cls._row_to_dict(row)

    @classmethod
    def get_all(cls) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(f"SELECT * FROM {cls.table_name} ORDER BY {cls.primary_key} DESC")
        return [cls._row_to_dict(row) for row in rows]

    @classmethod
    def create(cls, data: Dict[str, Any]) -> int:
        db = get_db()
        fields = list(data.keys())
        placeholders = ", ".join(["?" for _ in fields])
        values = tuple(data.values())
        sql = f"INSERT INTO {cls.table_name} ({', '.join(fields)}) VALUES ({placeholders})"
        db.execute(sql, values)
        return db.lastrowid()

    @classmethod
    def update(cls, record_id: int, data: Dict[str, Any]) -> bool:
        db = get_db()
        fields = [f"{k} = ?" for k in data.keys()]
        values = tuple(data.values()) + (record_id,)
        sql = f"UPDATE {cls.table_name} SET {', '.join(fields)} WHERE {cls.primary_key} = ?"
        cursor = db.execute(sql, values)
        return cursor.rowcount > 0

    @classmethod
    def delete(cls, record_id: int) -> bool:
        db = get_db()
        cursor = db.execute(f"DELETE FROM {cls.table_name} WHERE {cls.primary_key} = ?", (record_id,))
        return cursor.rowcount > 0


class Category(BaseModel):
    table_name = "categories"

    @classmethod
    def get_by_name(cls, name: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        row = db.fetchone("SELECT * FROM categories WHERE name = ?", (name,))
        return cls._row_to_dict(row)

    @classmethod
    def search(cls, keyword: str) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            "SELECT * FROM categories WHERE name LIKE ? ORDER BY name",
            (f"%{keyword}%",)
        )
        return [cls._row_to_dict(row) for row in rows]


class Supplier(BaseModel):
    table_name = "suppliers"

    @classmethod
    def search(cls, keyword: str) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            "SELECT * FROM suppliers WHERE name LIKE ? OR phone LIKE ? ORDER BY name",
            (f"%{keyword}%", f"%{keyword}%")
        )
        return [cls._row_to_dict(row) for row in rows]


class Product(BaseModel):
    table_name = "products"

    @classmethod
    def get_by_barcode(cls, barcode: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        row = db.fetchone("SELECT * FROM products WHERE barcode = ?", (barcode,))
        return cls._row_to_dict(row)

    @classmethod
    def search(cls, keyword: str) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT p.*, c.name as category_name, s.name as supplier_name
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               LEFT JOIN suppliers s ON p.supplier_id = s.id
               WHERE p.barcode LIKE ? OR p.name LIKE ?
               ORDER BY p.name''',
            (f"%{keyword}%", f"%{keyword}%")
        )
        return [cls._row_to_dict(row) for row in rows]

    @classmethod
    def get_low_stock(cls, threshold: int = 10) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT p.*, c.name as category_name
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               WHERE p.stock <= ? AND p.is_active = 1
               ORDER BY p.stock ASC''',
            (threshold,)
        )
        return [cls._row_to_dict(row) for row in rows]

    @classmethod
    def update_stock(cls, product_id: int, quantity: int, operator: str = None):
        db = get_db()
        product = cls.get_by_id(product_id)
        if not product:
            raise ValueError(f"产品不存在: {product_id}")
        
        previous_stock = product['stock']
        new_stock = previous_stock + quantity
        
        db.execute(
            "UPDATE products SET stock = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_stock, product_id)
        )
        return previous_stock, new_stock

    @classmethod
    def get_all_with_category(cls) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT p.*, c.name as category_name, s.name as supplier_name
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               LEFT JOIN suppliers s ON p.supplier_id = s.id
               ORDER BY p.name'''
        )
        return [cls._row_to_dict(row) for row in rows]


class InventoryRecord(BaseModel):
    table_name = "inventory_records"

    @classmethod
    def add_stock(cls, product_id: int, quantity: int, purchase_price: Decimal = None,
                  supplier_id: int = None, operator: str = None, remark: str = None) -> int:
        db = get_db()
        product = Product.get_by_id(product_id)
        if not product:
            raise ValueError(f"产品不存在: {product_id}")
        
        previous_stock, new_stock = Product.update_stock(product_id, quantity, operator)
        
        total_amount = None
        if purchase_price:
            total_amount = purchase_price * quantity
        
        data = {
            'product_id': product_id,
            'type': 'in',
            'quantity': quantity,
            'previous_stock': previous_stock,
            'new_stock': new_stock,
            'purchase_price': purchase_price,
            'total_amount': total_amount,
            'supplier_id': supplier_id,
            'operator': operator,
            'remark': remark
        }
        return cls.create(data)

    @classmethod
    def reduce_stock(cls, product_id: int, quantity: int, operator: str = None, remark: str = None) -> int:
        db = get_db()
        product = Product.get_by_id(product_id)
        if not product:
            raise ValueError(f"产品不存在: {product_id}")
        
        if product['stock'] < quantity:
            raise ValueError(f"库存不足: 当前库存 {product['stock']}, 需要 {quantity}")
        
        previous_stock, new_stock = Product.update_stock(product_id, -quantity, operator)
        
        data = {
            'product_id': product_id,
            'type': 'out',
            'quantity': quantity,
            'previous_stock': previous_stock,
            'new_stock': new_stock,
            'operator': operator,
            'remark': remark
        }
        return cls.create(data)

    @classmethod
    def get_by_product(cls, product_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT ir.*, s.name as supplier_name
               FROM inventory_records ir
               LEFT JOIN suppliers s ON ir.supplier_id = s.id
               WHERE ir.product_id = ?
               ORDER BY ir.created_at DESC
               LIMIT ?''',
            (product_id, limit)
        )
        return [cls._row_to_dict(row) for row in rows]

    @classmethod
    def get_by_date_range(cls, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT ir.*, p.name as product_name, p.barcode, s.name as supplier_name
               FROM inventory_records ir
               LEFT JOIN products p ON ir.product_id = p.id
               LEFT JOIN suppliers s ON ir.supplier_id = s.id
               WHERE DATE(ir.created_at) BETWEEN ? AND ?
               ORDER BY ir.created_at DESC''',
            (start_date.strftime(DATE_FORMAT), end_date.strftime(DATE_FORMAT))
        )
        return [cls._row_to_dict(row) for row in rows]


class Discount(BaseModel):
    table_name = "discounts"

    @classmethod
    def get_active(cls) -> List[Dict[str, Any]]:
        db = get_db()
        today = date.today().strftime(DATE_FORMAT)
        rows = db.fetchall(
            '''SELECT * FROM discounts 
               WHERE is_active = 1 
               AND (start_date IS NULL OR start_date <= ?)
               AND (end_date IS NULL OR end_date >= ?)
               ORDER BY created_at DESC''',
            (today, today)
        )
        return [cls._row_to_dict(row) for row in rows]

    @classmethod
    def calculate_discount(cls, discount_id: int, subtotal: Decimal) -> Decimal:
        discount = cls.get_by_id(discount_id)
        if not discount or not discount['is_active']:
            return Decimal('0.00')
        
        if discount['min_amount'] and subtotal < discount['min_amount']:
            return Decimal('0.00')
        
        if discount['type'] == 'percentage':
            return subtotal * discount['value'] / Decimal('100')
        elif discount['type'] in ['fixed', 'coupon']:
            return min(discount['value'], subtotal)
        
        return Decimal('0.00')


class SaleOrder(BaseModel):
    table_name = "sale_orders"

    @classmethod
    def generate_order_no(cls) -> str:
        now = datetime.now()
        date_str = now.strftime("%Y%m%d")
        db = get_db()
        row = db.fetchone(
            "SELECT COUNT(*) as count FROM sale_orders WHERE DATE(created_at) = ?",
            (now.strftime(DATE_FORMAT),)
        )
        count = row['count'] + 1
        return f"SO{date_str}{count:06d}"

    @classmethod
    def create_order(cls, order_data: Dict[str, Any], items: List[Dict[str, Any]],
                     payments: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        db = get_db()
        
        order_no = cls.generate_order_no()
        order_data['order_no'] = order_no
        
        order_id = cls.create(order_data)
        
        total_quantity = 0
        subtotal = Decimal('0.00')
        
        for item in items:
            item['order_id'] = order_id
            item['subtotal'] = item['quantity'] * item['unit_price']
            SaleOrderItem.create(item)
            
            total_quantity += item['quantity']
            subtotal += item['subtotal']
            
            product = Product.get_by_id(item['product_id'])
            if product and product['stock'] < item['quantity']:
                raise ValueError(f"商品 {product['name']} 库存不足")
            
            InventoryRecord.reduce_stock(
                item['product_id'],
                item['quantity'],
                operator=order_data.get('operator'),
                remark=f"销售出库: 订单 {order_no}"
            )
        
        discount_amount = order_data.get('discount_amount', Decimal('0.00'))
        total_amount = subtotal - discount_amount
        
        cls.update(order_id, {
            'total_quantity': total_quantity,
            'subtotal': subtotal,
            'total_amount': total_amount
        })
        
        if payments:
            total_paid = Decimal('0.00')
            for payment in payments:
                payment['order_id'] = order_id
                Payment.create(payment)
                total_paid += payment['amount']
            
            change_amount = total_paid - total_amount if total_paid > total_amount else Decimal('0.00')
            cls.update(order_id, {
                'paid_amount': total_paid,
                'change_amount': change_amount
            })
        
        return cls.get_by_id(order_id)

    @classmethod
    def get_by_date_range(cls, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT * FROM sale_orders 
               WHERE DATE(created_at) BETWEEN ? AND ?
               ORDER BY created_at DESC''',
            (start_date.strftime(DATE_FORMAT), end_date.strftime(DATE_FORMAT))
        )
        return [cls._row_to_dict(row) for row in rows]

    @classmethod
    def get_by_order_no(cls, order_no: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        row = db.fetchone("SELECT * FROM sale_orders WHERE order_no = ?", (order_no,))
        return cls._row_to_dict(row)

    @classmethod
    def get_unsettled_orders(cls, settlement_date: date) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT * FROM sale_orders 
               WHERE DATE(created_at) = ? AND settlement_id IS NULL
               ORDER BY created_at''',
            (settlement_date.strftime(DATE_FORMAT),)
        )
        return [cls._row_to_dict(row) for row in rows]


class SaleOrderItem(BaseModel):
    table_name = "sale_order_items"

    @classmethod
    def get_by_order(cls, order_id: int) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            "SELECT * FROM sale_order_items WHERE order_id = ? ORDER BY id",
            (order_id,)
        )
        return [cls._row_to_dict(row) for row in rows]


class Payment(BaseModel):
    table_name = "payments"

    @classmethod
    def get_by_order(cls, order_id: int) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            "SELECT * FROM payments WHERE order_id = ? ORDER BY id",
            (order_id,)
        )
        return [cls._row_to_dict(row) for row in rows]

    @classmethod
    def get_by_date_range(cls, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT p.*, so.order_no
               FROM payments p
               LEFT JOIN sale_orders so ON p.order_id = so.id
               WHERE DATE(p.created_at) BETWEEN ? AND ?
               ORDER BY p.created_at DESC''',
            (start_date.strftime(DATE_FORMAT), end_date.strftime(DATE_FORMAT))
        )
        return [cls._row_to_dict(row) for row in rows]


class DailySettlement(BaseModel):
    table_name = "daily_settlements"

    @classmethod
    def create_settlement(cls, settlement_date: date, operator: str = None) -> Dict[str, Any]:
        db = get_db()
        
        existing = cls.get_by_date(settlement_date)
        if existing:
            if existing['is_locked']:
                raise ValueError(f"{settlement_date} 已扎账，无法重复操作")
            return existing
        
        orders = SaleOrder.get_unsettled_orders(settlement_date)
        
        total_orders = len(orders)
        total_sales = Decimal('0.00')
        total_discount = Decimal('0.00')
        total_profit = Decimal('0.00')
        
        payment_totals = {
            'cash': Decimal('0.00'),
            'wechat': Decimal('0.00'),
            'alipay': Decimal('0.00'),
            'card': Decimal('0.00'),
            'credit': Decimal('0.00')
        }
        
        for order in orders:
            total_sales += order['total_amount']
            total_discount += order['discount_amount']
            
            items = SaleOrderItem.get_by_order(order['id'])
            for item in items:
                if item.get('cost_price'):
                    profit = (item['unit_price'] - item['cost_price']) * item['quantity']
                    total_profit += profit
            
            payments = Payment.get_by_order(order['id'])
            for payment in payments:
                method = payment['payment_method']
                if method in payment_totals:
                    payment_totals[method] += payment['amount']
        
        settlement_data = {
            'settlement_date': settlement_date.strftime(DATE_FORMAT),
            'total_orders': total_orders,
            'total_sales': total_sales,
            'total_discount': total_discount,
            'total_profit': total_profit,
            'cash_amount': payment_totals['cash'],
            'wechat_amount': payment_totals['wechat'],
            'alipay_amount': payment_totals['alipay'],
            'card_amount': payment_totals['card'],
            'credit_amount': payment_totals['credit'],
            'operator': operator
        }
        
        settlement_id = cls.create(settlement_data)
        
        for order in orders:
            SaleOrder.update(order['id'], {'settlement_id': settlement_id})
        
        return cls.get_by_id(settlement_id)

    @classmethod
    def get_by_date(cls, settlement_date: date) -> Optional[Dict[str, Any]]:
        db = get_db()
        row = db.fetchone(
            "SELECT * FROM daily_settlements WHERE settlement_date = ?",
            (settlement_date.strftime(DATE_FORMAT),)
        )
        return cls._row_to_dict(row)

    @classmethod
    def get_by_date_range(cls, start_date: date, end_date: date) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT * FROM daily_settlements 
               WHERE settlement_date BETWEEN ? AND ?
               ORDER BY settlement_date DESC''',
            (start_date.strftime(DATE_FORMAT), end_date.strftime(DATE_FORMAT))
        )
        return [cls._row_to_dict(row) for row in rows]

    @classmethod
    def lock_settlement(cls, settlement_id: int) -> bool:
        return cls.update(settlement_id, {'is_locked': True})


class User(BaseModel):
    table_name = "users"

    @classmethod
    def authenticate(cls, username: str, password: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        row = db.fetchone(
            "SELECT * FROM users WHERE username = ? AND password = ? AND is_active = 1",
            (username, password)
        )
        if row:
            db.execute(
                "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?",
                (row['id'],)
            )
        return cls._row_to_dict(row)

    @classmethod
    def get_by_username(cls, username: str) -> Optional[Dict[str, Any]]:
        db = get_db()
        row = db.fetchone("SELECT * FROM users WHERE username = ?", (username,))
        return cls._row_to_dict(row)


class SystemLog(BaseModel):
    table_name = "system_logs"

    @classmethod
    def log(cls, log_type: str, action: str, details: str = None, operator: str = None):
        data = {
            'type': log_type,
            'action': action,
            'details': details,
            'operator': operator
        }
        return cls.create(data)

    @classmethod
    def get_by_date_range(cls, start_date: date, end_date: date, limit: int = 100) -> List[Dict[str, Any]]:
        db = get_db()
        rows = db.fetchall(
            '''SELECT * FROM system_logs 
               WHERE DATE(created_at) BETWEEN ? AND ?
               ORDER BY created_at DESC
               LIMIT ?''',
            (start_date.strftime(DATE_FORMAT), end_date.strftime(DATE_FORMAT), limit)
        )
        return [cls._row_to_dict(row) for row in rows]
