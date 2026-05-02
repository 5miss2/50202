from app import db
from datetime import datetime, date
from decimal import Decimal
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin


class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    real_name = db.Column(db.String(50))
    role = db.Column(db.String(20), default='cashier')
    is_active = db.Column(db.Boolean, default=True)
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'real_name': self.real_name,
            'role': self.role,
            'is_active': self.is_active
        }


class Category(db.Model):
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    products = db.relationship('Product', backref='category', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description
        }


class Supplier(db.Model):
    __tablename__ = 'suppliers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact_person = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    address = db.Column(db.String(200))
    email = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    products = db.relationship('Product', backref='supplier', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'contact_person': self.contact_person,
            'phone': self.phone,
            'address': self.address,
            'email': self.email
        }


class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    barcode = db.Column(db.String(50), unique=True)
    name = db.Column(db.String(200), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    unit = db.Column(db.String(20), default='个')
    purchase_price = db.Column(db.Numeric(10, 2), default=0.00)
    selling_price = db.Column(db.Numeric(10, 2), default=0.00)
    stock = db.Column(db.Integer, default=0)
    min_stock = db.Column(db.Integer, default=10)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    inventory_records = db.relationship('InventoryRecord', backref='product', lazy=True)
    order_items = db.relationship('SaleOrderItem', backref='product', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'barcode': self.barcode,
            'name': self.name,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'supplier_id': self.supplier_id,
            'supplier_name': self.supplier.name if self.supplier else None,
            'unit': self.unit,
            'purchase_price': float(self.purchase_price) if self.purchase_price else 0,
            'selling_price': float(self.selling_price) if self.selling_price else 0,
            'stock': self.stock,
            'min_stock': self.min_stock,
            'description': self.description,
            'is_active': self.is_active
        }


class InventoryRecord(db.Model):
    __tablename__ = 'inventory_records'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    previous_stock = db.Column(db.Integer)
    new_stock = db.Column(db.Integer)
    purchase_price = db.Column(db.Numeric(10, 2))
    total_amount = db.Column(db.Numeric(10, 2))
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'))
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    supplier = db.relationship('Supplier', backref='inventory_records')
    operator = db.relationship('User', backref='inventory_records')
    
    def to_dict(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else None,
            'type': self.type,
            'type_name': '入库' if self.type == 'in' else '出库',
            'quantity': self.quantity,
            'previous_stock': self.previous_stock,
            'new_stock': self.new_stock,
            'purchase_price': float(self.purchase_price) if self.purchase_price else 0,
            'total_amount': float(self.total_amount) if self.total_amount else 0,
            'supplier_name': self.supplier.name if self.supplier else None,
            'operator_name': self.operator.real_name if self.operator else None,
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class Discount(db.Model):
    __tablename__ = 'discounts'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    value = db.Column(db.Numeric(10, 2), nullable=False)
    min_amount = db.Column(db.Numeric(10, 2), default=0.00)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'value': float(self.value) if self.value else 0,
            'min_amount': float(self.min_amount) if self.min_amount else 0,
            'is_active': self.is_active,
            'display': self._get_display_text()
        }
    
    def _get_display_text(self):
        if self.type == 'percentage':
            return f"{self.name} ({self.value}%)"
        else:
            return f"{self.name} (减{self.value}元)"


class SaleOrder(db.Model):
    __tablename__ = 'sale_orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(30), unique=True, nullable=False)
    customer_name = db.Column(db.String(100))
    customer_phone = db.Column(db.String(20))
    total_quantity = db.Column(db.Integer, default=0)
    subtotal = db.Column(db.Numeric(10, 2), default=0.00)
    discount_amount = db.Column(db.Numeric(10, 2), default=0.00)
    discount_id = db.Column(db.Integer, db.ForeignKey('discounts.id'))
    total_amount = db.Column(db.Numeric(10, 2), default=0.00)
    paid_amount = db.Column(db.Numeric(10, 2), default=0.00)
    change_amount = db.Column(db.Numeric(10, 2), default=0.00)
    status = db.Column(db.String(20), default='completed')
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    settlement_id = db.Column(db.Integer, db.ForeignKey('daily_settlements.id'))
    
    items = db.relationship('SaleOrderItem', backref='order', lazy=True, cascade='all, delete-orphan')
    payments = db.relationship('Payment', backref='order', lazy=True, cascade='all, delete-orphan')
    operator = db.relationship('User', backref='orders')
    discount = db.relationship('Discount', backref='orders')
    
    def to_dict(self):
        return {
            'id': self.id,
            'order_no': self.order_no,
            'customer_name': self.customer_name,
            'customer_phone': self.customer_phone,
            'total_quantity': self.total_quantity,
            'subtotal': float(self.subtotal) if self.subtotal else 0,
            'discount_amount': float(self.discount_amount) if self.discount_amount else 0,
            'total_amount': float(self.total_amount) if self.total_amount else 0,
            'paid_amount': float(self.paid_amount) if self.paid_amount else 0,
            'change_amount': float(self.change_amount) if self.change_amount else 0,
            'status': self.status,
            'status_name': self._get_status_name(),
            'operator_name': self.operator.real_name if self.operator else None,
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
    
    def _get_status_name(self):
        status_map = {
            'completed': '已完成',
            'voided': '已作废',
            'pending': '待支付'
        }
        return status_map.get(self.status, '未知')


class SaleOrderItem(db.Model):
    __tablename__ = 'sale_order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('sale_orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    product_name = db.Column(db.String(200), nullable=False)
    barcode = db.Column(db.String(50))
    unit = db.Column(db.String(20))
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    cost_price = db.Column(db.Numeric(10, 2))
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def to_dict(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'product_name': self.product_name,
            'barcode': self.barcode,
            'unit': self.unit,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price) if self.unit_price else 0,
            'subtotal': float(self.subtotal) if self.subtotal else 0
        }


class Payment(db.Model):
    __tablename__ = 'payments'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('sale_orders.id'), nullable=False)
    payment_method = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    transaction_id = db.Column(db.String(100))
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    operator = db.relationship('User', backref='payments')
    
    PAYMENT_METHODS = {
        'cash': '现金',
        'wechat': '微信支付',
        'alipay': '支付宝',
        'card': '银行卡',
        'credit': '赊账'
    }
    
    def to_dict(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'payment_method': self.payment_method,
            'payment_method_name': self.PAYMENT_METHODS.get(self.payment_method, self.payment_method),
            'amount': float(self.amount) if self.amount else 0,
            'transaction_id': self.transaction_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }


class DailySettlement(db.Model):
    __tablename__ = 'daily_settlements'
    
    id = db.Column(db.Integer, primary_key=True)
    settlement_date = db.Column(db.Date, unique=True, nullable=False)
    total_orders = db.Column(db.Integer, default=0)
    total_sales = db.Column(db.Numeric(10, 2), default=0.00)
    total_discount = db.Column(db.Numeric(10, 2), default=0.00)
    total_profit = db.Column(db.Numeric(10, 2), default=0.00)
    cash_amount = db.Column(db.Numeric(10, 2), default=0.00)
    wechat_amount = db.Column(db.Numeric(10, 2), default=0.00)
    alipay_amount = db.Column(db.Numeric(10, 2), default=0.00)
    card_amount = db.Column(db.Numeric(10, 2), default=0.00)
    credit_amount = db.Column(db.Numeric(10, 2), default=0.00)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_locked = db.Column(db.Boolean, default=False)
    
    orders = db.relationship('SaleOrder', backref='settlement', lazy=True)
    operator = db.relationship('User', backref='settlements')
    
    def to_dict(self):
        return {
            'id': self.id,
            'settlement_date': self.settlement_date.strftime('%Y-%m-%d') if self.settlement_date else None,
            'total_orders': self.total_orders,
            'total_sales': float(self.total_sales) if self.total_sales else 0,
            'total_discount': float(self.total_discount) if self.total_discount else 0,
            'total_profit': float(self.total_profit) if self.total_profit else 0,
            'cash_amount': float(self.cash_amount) if self.cash_amount else 0,
            'wechat_amount': float(self.wechat_amount) if self.wechat_amount else 0,
            'alipay_amount': float(self.alipay_amount) if self.alipay_amount else 0,
            'card_amount': float(self.card_amount) if self.card_amount else 0,
            'credit_amount': float(self.credit_amount) if self.credit_amount else 0,
            'operator_name': self.operator.real_name if self.operator else None,
            'is_locked': self.is_locked,
            'status': '已锁定' if self.is_locked else '未锁定'
        }


class SystemLog(db.Model):
    __tablename__ = 'system_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(50), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text)
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    operator = db.relationship('User', backref='logs')
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'action': self.action,
            'details': self.details,
            'operator_name': self.operator.real_name if self.operator else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
