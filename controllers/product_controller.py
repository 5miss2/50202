from decimal import Decimal
from typing import List, Dict, Any, Optional
from datetime import date
from models import (
    Product, Category, Supplier, InventoryRecord,
    SystemLog
)
from config import STOCK_ALERT_THRESHOLD


class ProductController:
    @staticmethod
    def add_product(product_data: Dict[str, Any], operator: str = None) -> int:
        if not product_data.get('name'):
            raise ValueError("商品名称不能为空")
        
        existing = None
        if product_data.get('barcode'):
            existing = Product.get_by_barcode(product_data['barcode'])
        
        if existing:
            raise ValueError(f"条码 {product_data['barcode']} 已存在")
        
        product_data.setdefault('purchase_price', Decimal('0.00'))
        product_data.setdefault('selling_price', Decimal('0.00'))
        product_data.setdefault('stock', 0)
        product_data.setdefault('min_stock', STOCK_ALERT_THRESHOLD)
        product_data.setdefault('is_active', True)
        product_data.setdefault('unit', '个')
        
        product_id = Product.create(product_data)
        
        SystemLog.log(
            log_type='product',
            action='add',
            details=f"新增商品: {product_data['name']}",
            operator=operator
        )
        
        return product_id

    @staticmethod
    def update_product(product_id: int, product_data: Dict[str, Any], operator: str = None) -> bool:
        product = Product.get_by_id(product_id)
        if not product:
            raise ValueError(f"商品不存在: {product_id}")
        
        if 'barcode' in product_data and product_data['barcode'] != product['barcode']:
            existing = Product.get_by_barcode(product_data['barcode'])
            if existing and existing['id'] != product_id:
                raise ValueError(f"条码 {product_data['barcode']} 已存在")
        
        result = Product.update(product_id, product_data)
        
        if result:
            SystemLog.log(
                log_type='product',
                action='update',
                details=f"修改商品: {product['name']}",
                operator=operator
            )
        
        return result

    @staticmethod
    def delete_product(product_id: int, operator: str = None) -> bool:
        product = Product.get_by_id(product_id)
        if not product:
            raise ValueError(f"商品不存在: {product_id}")
        
        if product['stock'] > 0:
            raise ValueError("商品有库存，无法删除")
        
        result = Product.delete(product_id)
        
        if result:
            SystemLog.log(
                log_type='product',
                action='delete',
                details=f"删除商品: {product['name']}",
                operator=operator
            )
        
        return result

    @staticmethod
    def get_product(product_id: int) -> Optional[Dict[str, Any]]:
        return Product.get_by_id(product_id)

    @staticmethod
    def get_product_by_barcode(barcode: str) -> Optional[Dict[str, Any]]:
        return Product.get_by_barcode(barcode)

    @staticmethod
    def search_products(keyword: str) -> List[Dict[str, Any]]:
        return Product.search(keyword)

    @staticmethod
    def get_all_products() -> List[Dict[str, Any]]:
        return Product.get_all_with_category()

    @staticmethod
    def get_low_stock_products(threshold: int = None) -> List[Dict[str, Any]]:
        if threshold is None:
            threshold = STOCK_ALERT_THRESHOLD
        return Product.get_low_stock(threshold)

    @staticmethod
    def stock_in(product_id: int, quantity: int, purchase_price: Decimal = None,
                 supplier_id: int = None, operator: str = None, remark: str = None) -> int:
        product = Product.get_by_id(product_id)
        if not product:
            raise ValueError(f"商品不存在: {product_id}")
        
        if quantity <= 0:
            raise ValueError("入库数量必须大于0")
        
        record_id = InventoryRecord.add_stock(
            product_id=product_id,
            quantity=quantity,
            purchase_price=purchase_price,
            supplier_id=supplier_id,
            operator=operator,
            remark=remark
        )
        
        SystemLog.log(
            log_type='inventory',
            action='stock_in',
            details=f"商品入库: {product['name']}, 数量: {quantity}",
            operator=operator
        )
        
        return record_id

    @staticmethod
    def get_inventory_records(product_id: int = None, start_date: date = None, 
                              end_date: date = None) -> List[Dict[str, Any]]:
        if product_id:
            return InventoryRecord.get_by_product(product_id)
        elif start_date and end_date:
            return InventoryRecord.get_by_date_range(start_date, end_date)
        return []

    @staticmethod
    def add_category(name: str, description: str = None, operator: str = None) -> int:
        if not name:
            raise ValueError("分类名称不能为空")
        
        existing = Category.get_by_name(name)
        if existing:
            raise ValueError(f"分类 {name} 已存在")
        
        category_id = Category.create({'name': name, 'description': description})
        
        SystemLog.log(
            log_type='category',
            action='add',
            details=f"新增分类: {name}",
            operator=operator
        )
        
        return category_id

    @staticmethod
    def get_all_categories() -> List[Dict[str, Any]]:
        return Category.get_all()

    @staticmethod
    def add_supplier(supplier_data: Dict[str, Any], operator: str = None) -> int:
        if not supplier_data.get('name'):
            raise ValueError("供应商名称不能为空")
        
        supplier_id = Supplier.create(supplier_data)
        
        SystemLog.log(
            log_type='supplier',
            action='add',
            details=f"新增供应商: {supplier_data['name']}",
            operator=operator
        )
        
        return supplier_id

    @staticmethod
    def get_all_suppliers() -> List[Dict[str, Any]]:
        return Supplier.get_all()

    @staticmethod
    def search_suppliers(keyword: str) -> List[Dict[str, Any]]:
        return Supplier.search(keyword)
