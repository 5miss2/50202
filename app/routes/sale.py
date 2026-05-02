from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_required, current_user
from app import db
from app.models import (
    Product, Discount, SaleOrder, SaleOrderItem, Payment,
    InventoryRecord, SystemLog
)
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import func
import json

sale_bp = Blueprint('sale', __name__)

@sale_bp.route('/')
@login_required
def index():
    discounts = Discount.query.filter_by(is_active=True).all()
    
    today = date.today()
    today_orders = SaleOrder.query.filter(
        func.date(SaleOrder.created_at) == today,
        SaleOrder.status == 'completed'
    ).order_by(SaleOrder.created_at.desc()).limit(10).all()
    
    return render_template(
        'sale/checkout.html',
        discounts=discounts,
        today_orders=today_orders
    )

@sale_bp.route('/api/active_discounts')
@login_required
def api_active_discounts():
    today = date.today()
    discounts = Discount.query.filter(
        Discount.is_active == True,
        (Discount.start_date == None) | (Discount.start_date <= today),
        (Discount.end_date == None) | (Discount.end_date >= today)
    ).all()
    
    return jsonify([d.to_dict() for d in discounts])

@sale_bp.route('/api/calculate_discount', methods=['POST'])
@login_required
def api_calculate_discount():
    data = request.get_json()
    subtotal = Decimal(str(data.get('subtotal', 0)))
    discount_id = data.get('discount_id')
    
    if not discount_id:
        return jsonify({'discount_amount': 0})
    
    discount = Discount.query.get(discount_id)
    if not discount or not discount.is_active:
        return jsonify({'discount_amount': 0})
    
    if discount.min_amount and subtotal < discount.min_amount:
        return jsonify({'discount_amount': 0})
    
    discount_amount = Decimal('0')
    if discount.type == 'percentage':
        discount_amount = subtotal * discount.value / Decimal('100')
    else:
        discount_amount = min(discount.value, subtotal)
    
    return jsonify({'discount_amount': float(discount_amount)})

@sale_bp.route('/checkout', methods=['POST'])
@login_required
def checkout():
    try:
        data = request.get_json()
        
        cart_items = data.get('items', [])
        if not cart_items:
            return jsonify({'success': False, 'message': '购物车为空'})
        
        discount_id = data.get('discount_id')
        customer_name = data.get('customer_name')
        customer_phone = data.get('customer_phone')
        payments = data.get('payments', [])
        remark = data.get('remark')
        
        subtotal = Decimal('0')
        total_quantity = 0
        order_items = []
        
        for item in cart_items:
            product = Product.query.get(item['product_id'])
            if not product:
                return jsonify({'success': False, 'message': f'商品不存在: {item.get("product_name")}'})
            
            if product.stock < item['quantity']:
                return jsonify({'success': False, 'message': f'库存不足: {product.name}'})
            
            quantity = item['quantity']
            unit_price = Decimal(str(item['unit_price']))
            item_subtotal = quantity * unit_price
            
            subtotal += item_subtotal
            total_quantity += quantity
            
            order_items.append({
                'product': product,
                'product_name': product.name,
                'barcode': product.barcode,
                'unit': product.unit,
                'quantity': quantity,
                'unit_price': unit_price,
                'subtotal': item_subtotal,
                'cost_price': product.purchase_price
            })
        
        discount_amount = Decimal('0')
        if discount_id:
            discount = Discount.query.get(discount_id)
            if discount and discount.is_active:
                if discount.type == 'percentage':
                    discount_amount = subtotal * discount.value / Decimal('100')
                else:
                    discount_amount = min(discount.value, subtotal)
        
        total_amount = subtotal - discount_amount
        
        total_paid = Decimal('0')
        for p in payments:
            total_paid += Decimal(str(p.get('amount', 0)))
        
        if total_paid < total_amount:
            return jsonify({'success': False, 'message': '支付金额不足'})
        
        order_no = _generate_order_no()
        
        order = SaleOrder(
            order_no=order_no,
            customer_name=customer_name,
            customer_phone=customer_phone,
            total_quantity=total_quantity,
            subtotal=subtotal,
            discount_amount=discount_amount,
            discount_id=discount_id,
            total_amount=total_amount,
            paid_amount=total_paid,
            change_amount=max(total_paid - total_amount, Decimal('0')),
            status='completed',
            operator_id=current_user.id,
            remark=remark
        )
        db.session.add(order)
        db.session.flush()
        
        for item in order_items:
            order_item = SaleOrderItem(
                order_id=order.id,
                product_id=item['product'].id,
                product_name=item['product_name'],
                barcode=item['barcode'],
                unit=item['unit'],
                quantity=item['quantity'],
                unit_price=item['unit_price'],
                subtotal=item['subtotal'],
                cost_price=item['cost_price']
            )
            db.session.add(order_item)
            
            product = item['product']
            previous_stock = product.stock
            product.stock -= item['quantity']
            new_stock = product.stock
            
            inventory_record = InventoryRecord(
                product_id=product.id,
                type='out',
                quantity=item['quantity'],
                previous_stock=previous_stock,
                new_stock=new_stock,
                operator_id=current_user.id,
                remark=f'销售出库: 订单 {order_no}'
            )
            db.session.add(inventory_record)
        
        for p in payments:
            payment = Payment(
                order_id=order.id,
                payment_method=p.get('payment_method'),
                amount=Decimal(str(p.get('amount', 0))),
                transaction_id=p.get('transaction_id'),
                operator_id=current_user.id
            )
            db.session.add(payment)
        
        log = SystemLog(
            type='sale',
            action='checkout',
            details=f'完成销售订单: {order_no}, 金额: {total_amount}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'order': {
                'order_no': order_no,
                'total_amount': float(total_amount),
                'paid_amount': float(total_paid),
                'change_amount': float(max(total_paid - total_amount, Decimal('0')))
            }
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})

@sale_bp.route('/orders')
@login_required
def orders():
    return render_template('sale/orders.html')

@sale_bp.route('/api/orders')
@login_required
def api_orders():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    order_no = request.args.get('order_no')
    
    query = SaleOrder.query.order_by(SaleOrder.created_at.desc())
    
    if order_no:
        query = query.filter(SaleOrder.order_no.contains(order_no))
    else:
        if start_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d').date()
                query = query.filter(func.date(SaleOrder.created_at) >= start)
            except:
                pass
        
        if end_date:
            try:
                end = datetime.strptime(end_date, '%Y-%m-%d').date()
                query = query.filter(func.date(SaleOrder.created_at) <= end)
            except:
                pass
    
    orders = query.limit(200).all()
    return jsonify([o.to_dict() for o in orders])

@sale_bp.route('/api/order/<int:order_id>')
@login_required
def api_order_detail(order_id):
    order = SaleOrder.query.get_or_404(order_id)
    
    order_dict = order.to_dict()
    order_dict['items'] = [i.to_dict() for i in order.items]
    order_dict['payments'] = [p.to_dict() for p in order.payments]
    
    return jsonify(order_dict)

@sale_bp.route('/void/<int:order_id>', methods=['POST'])
@login_required
def void_order(order_id):
    order = SaleOrder.query.get_or_404(order_id)
    
    try:
        if order.settlement_id:
            return jsonify({'success': False, 'message': '订单已扎账，无法作废'})
        
        if order.status == 'voided':
            return jsonify({'success': False, 'message': '订单已作废'})
        
        for item in order.items:
            product = Product.query.get(item.product_id)
            if product:
                previous_stock = product.stock
                product.stock += item.quantity
                new_stock = product.stock
                
                inventory_record = InventoryRecord(
                    product_id=product.id,
                    type='in',
                    quantity=item.quantity,
                    previous_stock=previous_stock,
                    new_stock=new_stock,
                    operator_id=current_user.id,
                    remark=f'订单作废退回: {order.order_no}'
                )
                db.session.add(inventory_record)
        
        order.status = 'voided'
        
        log = SystemLog(
            type='sale',
            action='void',
            details=f'作废订单: {order.order_no}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        return jsonify({'success': True, 'message': '订单已作废'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})

def _generate_order_no():
    now = datetime.now()
    date_str = now.strftime("%Y%m%d")
    
    count = db.session.query(func.count(SaleOrder.id)).filter(
        func.date(SaleOrder.created_at) == now.date()
    ).scalar() or 0
    
    return f"SO{date_str}{count + 1:06d}"
