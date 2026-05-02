#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
商铺收银记账系统 - 全栈 Web 应用
基于 Flask + Bootstrap 开发
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import User, Category, Supplier, Product, Discount
from datetime import date

app = create_app()

@app.cli.command("init-db")
def init_db():
    """初始化数据库"""
    print("正在初始化数据库...")
    
    with app.app_context():
        db.create_all()
        
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                real_name='管理员',
                role='admin',
                is_active=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
        
        if not User.query.filter_by(username='cashier').first():
            cashier = User(
                username='cashier',
                real_name='收银员',
                role='cashier',
                is_active=True
            )
            cashier.set_password('123456')
            db.session.add(cashier)
        
        sample_categories = ['食品饮料', '日用百货', '烟酒茶糖', '水果蔬菜', '其他']
        for name in sample_categories:
            if not Category.query.filter_by(name=name).first():
                db.session.add(Category(name=name))
        
        sample_suppliers = [
            {'name': '本地食品供应商', 'contact_person': '张经理', 'phone': '13800138001'},
            {'name': '日用百货批发', 'contact_person': '李经理', 'phone': '13800138002'},
            {'name': '烟酒茶糖经销', 'contact_person': '王经理', 'phone': '13800138003'}
        ]
        for s in sample_suppliers:
            if not Supplier.query.filter_by(name=s['name']).first():
                db.session.add(Supplier(**s))
        
        sample_discounts = [
            {'name': '会员95折', 'type': 'percentage', 'value': 5, 'min_amount': 0},
            {'name': '满100减10', 'type': 'fixed', 'value': 10, 'min_amount': 100},
            {'name': '满500减50', 'type': 'fixed', 'value': 50, 'min_amount': 500}
        ]
        for d in sample_discounts:
            if not Discount.query.filter_by(name=d['name']).first():
                db.session.add(Discount(**d))
        
        db.session.commit()
        print("数据库初始化完成！")
        print("")
        print("默认账户:")
        print("  管理员: admin / admin123")
        print("  收银员: cashier / 123456")

@app.cli.command("create-sample-data")
def create_sample_data():
    """创建示例数据"""
    print("正在创建示例数据...")
    
    with app.app_context():
        categories = Category.query.all()
        suppliers = Supplier.query.all()
        
        sample_products = [
            {'barcode': '6901234567890', 'name': '可口可乐 330ml', 'unit': '罐', 'purchase_price': 2.50, 'selling_price': 3.50, 'stock': 100, 'min_stock': 20},
            {'barcode': '6901234567891', 'name': '农夫山泉 550ml', 'unit': '瓶', 'purchase_price': 1.20, 'selling_price': 2.00, 'stock': 200, 'min_stock': 50},
            {'barcode': '6901234567892', 'name': '康师傅方便面', 'unit': '袋', 'purchase_price': 3.50, 'selling_price': 5.00, 'stock': 80, 'min_stock': 30},
            {'barcode': '6901234567893', 'name': '金龙鱼调和油 5L', 'unit': '桶', 'purchase_price': 65.00, 'selling_price': 85.00, 'stock': 20, 'min_stock': 10},
            {'barcode': '6901234567894', 'name': '立白洗洁精', 'unit': '瓶', 'purchase_price': 8.50, 'selling_price': 12.00, 'stock': 50, 'min_stock': 20},
            {'barcode': '6901234567895', 'name': '红富士苹果', 'unit': '斤', 'purchase_price': 4.00, 'selling_price': 6.80, 'stock': 30, 'min_stock': 10},
            {'barcode': '6901234567896', 'name': '中华香烟 硬盒', 'unit': '条', 'purchase_price': 380.00, 'selling_price': 450.00, 'stock': 10, 'min_stock': 5},
            {'barcode': '6901234567897', 'name': '云南白药牙膏', 'unit': '支', 'purchase_price': 22.00, 'selling_price': 32.00, 'stock': 40, 'min_stock': 15}
        ]
        
        for i, p in enumerate(sample_products):
            if not Product.query.filter_by(barcode=p['barcode']).first():
                product = Product(
                    barcode=p['barcode'],
                    name=p['name'],
                    category_id=categories[i % len(categories)].id if categories else None,
                    supplier_id=suppliers[i % len(suppliers)].id if suppliers else None,
                    unit=p['unit'],
                    purchase_price=p['purchase_price'],
                    selling_price=p['selling_price'],
                    stock=p['stock'],
                    min_stock=p['min_stock'],
                    is_active=True
                )
                db.session.add(product)
        
        db.session.commit()
        print("示例数据创建完成！")

if __name__ == '__main__':
    print("=" * 50)
    print("   商铺收银记账系统")
    print("   全栈 Web 应用")
    print("=" * 50)
    print("")
    print("首次运行请先初始化数据库:")
    print("  flask init-db")
    print("")
    print("创建示例数据:")
    print("  flask create-sample-data")
    print("")
    print("默认账户:")
    print("  管理员: admin / admin123")
    print("  收银员: cashier / 123456")
    print("")
    print("=" * 50)
    print("正在启动服务器...")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
