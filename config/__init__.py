import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
DB_PATH = os.path.join(DATA_DIR, 'shop_system.db')
BACKUP_DIR = os.path.join(DATA_DIR, 'backups')
EXPORT_DIR = os.path.join(DATA_DIR, 'exports')

APP_NAME = "商铺收银记账系统"
VERSION = "1.0.0"

DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
DATE_FORMAT = "%Y-%m-%d"

PAYMENT_METHODS = {
    'cash': '现金',
    'wechat': '微信支付',
    'alipay': '支付宝',
    'card': '银行卡',
    'credit': '赊账'
}

DISCOUNT_TYPES = {
    'percentage': '百分比折扣',
    'fixed': '固定金额减免',
    'coupon': '优惠券'
}

STOCK_ALERT_THRESHOLD = 10

for dir_path in [DATA_DIR, BACKUP_DIR, EXPORT_DIR]:
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)
