from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from app import db
from app.models import User, SystemLog
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'
        
        if not username or not password:
            flash('请输入用户名和密码', 'warning')
            return render_template('login.html')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            if not user.is_active:
                flash('该账户已被禁用', 'danger')
                return render_template('login.html')
            
            login_user(user, remember=remember)
            user.last_login = datetime.now()
            db.session.commit()
            
            log = SystemLog(
                type='auth',
                action='login',
                details=f'用户 {user.real_name or user.username} 登录系统',
                operator_id=user.id
            )
            db.session.add(log)
            db.session.commit()
            
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        else:
            flash('用户名或密码错误', 'danger')
    
    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    log = SystemLog(
        type='auth',
        action='logout',
        details=f'用户 {current_user.real_name or current_user.username} 退出系统',
        operator_id=current_user.id
    )
    db.session.add(log)
    db.session.commit()
    
    logout_user()
    flash('您已成功退出登录', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        old_password = request.form.get('old_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not current_user.check_password(old_password):
            flash('原密码错误', 'danger')
            return render_template('change_password.html')
        
        if new_password != confirm_password:
            flash('两次输入的新密码不一致', 'danger')
            return render_template('change_password.html')
        
        if len(new_password) < 6:
            flash('密码长度不能少于6位', 'danger')
            return render_template('change_password.html')
        
        current_user.set_password(new_password)
        db.session.commit()
        
        log = SystemLog(
            type='auth',
            action='change_password',
            details=f'用户 {current_user.real_name or current_user.username} 修改了密码',
            operator_id=current_user.id
        )
        db.session.add(log)
        db.session.commit()
        
        flash('密码修改成功，请重新登录', 'success')
        return redirect(url_for('auth.logout'))
    
    return render_template('change_password.html')
