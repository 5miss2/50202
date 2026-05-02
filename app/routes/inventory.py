from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Product, InventoryRecord, Supplier, SystemLog
from datetime import datetime, date, timedelta
from decimal import Decimal
from sqlalchemy import func

inventory_bp = Blueprint('inventory', __name__)

@inventory_bp.route('/')
@login_required
def index():
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    suppliers = Supplier.query.all()
    
    return render_template(
        'inventory/in.html',
        products=products,
        suppliers=suppliers
    )

@inventory_bp.route('/in', methods=['POST'])
@login_required
def stock_in():
    try:
        product_id = request.form.get('product_id', type=int)
        quantity = request.form.get('quantity', type=int)
        purchase_price = Decimal(request.form.get('purchase_price', '0'))
        supplier_id = request.form.get('supplier_id', type=int) or None
        remark = request.form.get('remark') or None
        
        if not product_id or not quantity or quantity <= 0:
            flash('请选择商品并输入有效数量', 'danger')
            return redirect(url_for('inventory.index'))
        
        product = Product.query.get_or_404(product_id)
        
        previous_stock = product.stock
        product.stock += quantity
        new_stock = product.stock
        
        total_amount = purchase_price * quantity if purchase_price > 0 else None
        
        inventory_record = InventoryRecord(
            product_id=product_id,
            type='in',
            quantity=quantity,
            previous_stock=previous_stock,
            new_stock=new_stock,
            purchase_price=purchase_price if purchase_price > 0 else None,
            total_amount=total_amount,
            supplier_id=supplier_id,
            operator_id=current_user.id,
            remark=remark
        )
        db.session.add(inventory_record)
        
        log = SystemLog(
            type='inventory',
            action='stock_in',
            details=f'商品入库: {product.name}, 数量: {quantity}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        flash('入库成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'入库失败: {str(e)}', 'danger')
    
    return redirect(url_for('inventory.index'))

@inventory_bp.route('/records')
@login_required
def records():
    return render_template('inventory/records.html')

@inventory_bp.route('/api/records')
@login_required
def api_records():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = InventoryRecord.query.order_by(InventoryRecord.created_at.desc())
    
    if start_date:
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(func.date(InventoryRecord.created_at) >= start)
        except:
            pass
    
    if end_date:
        try:
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(func.date(InventoryRecord.created_at) <= end)
        except:
            pass
    
    records = query.limit(500).all()
    return jsonify([r.to_dict() for r in records])

@inventory_bp.route('/low_stock')
@login_required
def low_stock():
    return render_template('inventory/low_stock.html')

@inventory_bp.route('/api/low_stock')
@login_required
def api_low_stock():
    threshold = request.args.get('threshold', 10, type=int)
    
    products = Product.query.filter(
        Product.is_active == True,
        Product.stock <= threshold
    ).order_by(Product.stock.asc()).all()
    
    return jsonify([p.to_dict() for p in products])
