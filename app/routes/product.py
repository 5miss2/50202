from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Product, Category, Supplier, InventoryRecord, SystemLog
from datetime import datetime, date
from decimal import Decimal

product_bp = Blueprint('product', __name__)

@product_bp.route('/')
@login_required
def index():
    products = Product.query.filter_by(is_active=True).order_by(Product.id.desc()).all()
    categories = Category.query.all()
    suppliers = Supplier.query.all()
    
    return render_template(
        'product/list.html',
        products=products,
        categories=categories,
        suppliers=suppliers
    )

@product_bp.route('/api/list')
@login_required
def api_list():
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return jsonify([p.to_dict() for p in products])

@product_bp.route('/api/search')
@login_required
def api_search():
    keyword = request.args.get('keyword', '').strip()
    if not keyword:
        return jsonify([])
    
    products = Product.query.filter(
        Product.is_active == True,
        (Product.barcode.contains(keyword)) | (Product.name.contains(keyword))
    ).order_by(Product.name).all()
    
    return jsonify([p.to_dict() for p in products])

@product_bp.route('/api/<int:product_id>')
@login_required
def api_get(product_id):
    product = Product.query.get_or_404(product_id)
    return jsonify(product.to_dict())

@product_bp.route('/add', methods=['POST'])
@login_required
def add():
    try:
        product = Product(
            barcode=request.form.get('barcode') or None,
            name=request.form.get('name', '').strip(),
            category_id=request.form.get('category_id') or None,
            supplier_id=request.form.get('supplier_id') or None,
            unit=request.form.get('unit', '个'),
            purchase_price=Decimal(request.form.get('purchase_price', '0')),
            selling_price=Decimal(request.form.get('selling_price', '0')),
            stock=int(request.form.get('stock', '0')),
            min_stock=int(request.form.get('min_stock', '10')),
            description=request.form.get('description') or None,
            is_active=True
        )
        
        if not product.name:
            flash('商品名称不能为空', 'danger')
            return redirect(url_for('product.index'))
        
        db.session.add(product)
        db.session.flush()
        
        if product.stock > 0:
            inventory_record = InventoryRecord(
                product_id=product.id,
                type='in',
                quantity=product.stock,
                previous_stock=0,
                new_stock=product.stock,
                purchase_price=product.purchase_price,
                total_amount=product.purchase_price * product.stock,
                supplier_id=product.supplier_id,
                operator_id=current_user.id,
                remark='初始库存'
            )
            db.session.add(inventory_record)
        
        log = SystemLog(
            type='product',
            action='add',
            details=f'新增商品: {product.name}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        flash('商品添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'添加失败: {str(e)}', 'danger')
    
    return redirect(url_for('product.index'))

@product_bp.route('/edit/<int:product_id>', methods=['POST'])
@login_required
def edit(product_id):
    product = Product.query.get_or_404(product_id)
    
    try:
        product.barcode = request.form.get('barcode') or None
        product.name = request.form.get('name', '').strip()
        product.category_id = request.form.get('category_id') or None
        product.supplier_id = request.form.get('supplier_id') or None
        product.unit = request.form.get('unit', '个')
        product.purchase_price = Decimal(request.form.get('purchase_price', '0'))
        product.selling_price = Decimal(request.form.get('selling_price', '0'))
        product.min_stock = int(request.form.get('min_stock', '10'))
        product.description = request.form.get('description') or None
        
        if not product.name:
            flash('商品名称不能为空', 'danger')
            return redirect(url_for('product.index'))
        
        log = SystemLog(
            type='product',
            action='edit',
            details=f'修改商品: {product.name}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        flash('商品修改成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'修改失败: {str(e)}', 'danger')
    
    return redirect(url_for('product.index'))

@product_bp.route('/delete/<int:product_id>')
@login_required
def delete(product_id):
    product = Product.query.get_or_404(product_id)
    
    try:
        if product.stock > 0:
            flash('商品有库存，无法删除', 'danger')
            return redirect(url_for('product.index'))
        
        product.is_active = False
        
        log = SystemLog(
            type='product',
            action='delete',
            details=f'删除商品: {product.name}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        flash('商品已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除失败: {str(e)}', 'danger')
    
    return redirect(url_for('product.index'))

@product_bp.route('/category')
@login_required
def category():
    categories = Category.query.order_by(Category.name).all()
    return render_template('product/category.html', categories=categories)

@product_bp.route('/category/add', methods=['POST'])
@login_required
def add_category():
    try:
        name = request.form.get('name', '').strip()
        if not name:
            flash('分类名称不能为空', 'danger')
            return redirect(url_for('product.category'))
        
        existing = Category.query.filter_by(name=name).first()
        if existing:
            flash('分类名称已存在', 'danger')
            return redirect(url_for('product.category'))
        
        category = Category(
            name=name,
            description=request.form.get('description') or None
        )
        db.session.add(category)
        
        log = SystemLog(
            type='category',
            action='add',
            details=f'新增分类: {name}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        flash('分类添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'添加失败: {str(e)}', 'danger')
    
    return redirect(url_for('product.category'))

@product_bp.route('/category/delete/<int:category_id>')
@login_required
def delete_category(category_id):
    category = Category.query.get_or_404(category_id)
    
    try:
        if category.products:
            flash('该分类下有商品，无法删除', 'danger')
            return redirect(url_for('product.category'))
        
        db.session.delete(category)
        db.session.commit()
        
        flash('分类已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除失败: {str(e)}', 'danger')
    
    return redirect(url_for('product.category'))

@product_bp.route('/supplier')
@login_required
def supplier():
    suppliers = Supplier.query.order_by(Supplier.name).all()
    return render_template('product/supplier.html', suppliers=suppliers)

@product_bp.route('/supplier/add', methods=['POST'])
@login_required
def add_supplier():
    try:
        name = request.form.get('name', '').strip()
        if not name:
            flash('供应商名称不能为空', 'danger')
            return redirect(url_for('product.supplier'))
        
        supplier = Supplier(
            name=name,
            contact_person=request.form.get('contact_person') or None,
            phone=request.form.get('phone') or None,
            address=request.form.get('address') or None,
            email=request.form.get('email') or None
        )
        db.session.add(supplier)
        
        log = SystemLog(
            type='supplier',
            action='add',
            details=f'新增供应商: {name}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        flash('供应商添加成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'添加失败: {str(e)}', 'danger')
    
    return redirect(url_for('product.supplier'))

@product_bp.route('/supplier/edit/<int:supplier_id>', methods=['POST'])
@login_required
def edit_supplier(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)
    
    try:
        supplier.name = request.form.get('name', '').strip()
        supplier.contact_person = request.form.get('contact_person') or None
        supplier.phone = request.form.get('phone') or None
        supplier.address = request.form.get('address') or None
        supplier.email = request.form.get('email') or None
        
        if not supplier.name:
            flash('供应商名称不能为空', 'danger')
            return redirect(url_for('product.supplier'))
        
        log = SystemLog(
            type='supplier',
            action='edit',
            details=f'修改供应商: {supplier.name}',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        flash('供应商修改成功', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'修改失败: {str(e)}', 'danger')
    
    return redirect(url_for('product.supplier'))

@product_bp.route('/supplier/delete/<int:supplier_id>')
@login_required
def delete_supplier(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)
    
    try:
        if supplier.products:
            flash('该供应商下有商品，无法删除', 'danger')
            return redirect(url_for('product.supplier'))
        
        db.session.delete(supplier)
        db.session.commit()
        
        flash('供应商已删除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除失败: {str(e)}', 'danger')
    
    return redirect(url_for('product.supplier'))
