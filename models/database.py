import sqlite3
import os
from datetime import datetime
from contextlib import contextmanager
from config import DB_PATH, BACKUP_DIR, DATETIME_FORMAT


class DatabaseManager:
    _instance = None
    _conn = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._conn is None:
            self._connect()
            self._init_tables()

    def _connect(self):
        self._conn = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")

    def _init_tables(self):
        cursor = self._conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS suppliers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                contact_person TEXT,
                phone TEXT,
                address TEXT,
                email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                barcode TEXT UNIQUE,
                name TEXT NOT NULL,
                category_id INTEGER,
                supplier_id INTEGER,
                unit TEXT DEFAULT '个',
                purchase_price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                selling_price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                stock INTEGER DEFAULT 0,
                min_stock INTEGER DEFAULT 10,
                description TEXT,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories (id),
                FOREIGN KEY (supplier_id) REFERENCES suppliers (id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                previous_stock INTEGER,
                new_stock INTEGER,
                purchase_price DECIMAL(10,2),
                total_amount DECIMAL(10,2),
                supplier_id INTEGER,
                operator TEXT,
                remark TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products (id),
                FOREIGN KEY (supplier_id) REFERENCES suppliers (id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS discounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                value DECIMAL(10,2) NOT NULL,
                min_amount DECIMAL(10,2) DEFAULT 0.00,
                start_date DATE,
                end_date DATE,
                is_active BOOLEAN DEFAULT 1,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sale_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_no TEXT NOT NULL UNIQUE,
                customer_name TEXT,
                customer_phone TEXT,
                total_quantity INTEGER DEFAULT 0,
                subtotal DECIMAL(10,2) DEFAULT 0.00,
                discount_amount DECIMAL(10,2) DEFAULT 0.00,
                discount_id INTEGER,
                total_amount DECIMAL(10,2) DEFAULT 0.00,
                paid_amount DECIMAL(10,2) DEFAULT 0.00,
                change_amount DECIMAL(10,2) DEFAULT 0.00,
                status TEXT DEFAULT 'completed',
                operator TEXT,
                remark TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                settlement_id INTEGER,
                FOREIGN KEY (discount_id) REFERENCES discounts (id),
                FOREIGN KEY (settlement_id) REFERENCES daily_settlements (id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sale_order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                barcode TEXT,
                unit TEXT,
                quantity INTEGER NOT NULL,
                unit_price DECIMAL(10,2) NOT NULL,
                subtotal DECIMAL(10,2) NOT NULL,
                cost_price DECIMAL(10,2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES sale_orders (id),
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                payment_method TEXT NOT NULL,
                amount DECIMAL(10,2) NOT NULL,
                transaction_id TEXT,
                operator TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES sale_orders (id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_settlements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                settlement_date DATE NOT NULL UNIQUE,
                total_orders INTEGER DEFAULT 0,
                total_sales DECIMAL(10,2) DEFAULT 0.00,
                total_discount DECIMAL(10,2) DEFAULT 0.00,
                total_profit DECIMAL(10,2) DEFAULT 0.00,
                cash_amount DECIMAL(10,2) DEFAULT 0.00,
                wechat_amount DECIMAL(10,2) DEFAULT 0.00,
                alipay_amount DECIMAL(10,2) DEFAULT 0.00,
                card_amount DECIMAL(10,2) DEFAULT 0.00,
                credit_amount DECIMAL(10,2) DEFAULT 0.00,
                operator TEXT,
                remark TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_locked BOOLEAN DEFAULT 0
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                real_name TEXT,
                role TEXT DEFAULT 'cashier',
                is_active BOOLEAN DEFAULT 1,
                last_login TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT,
                operator TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_name ON products(name)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sale_orders_date ON sale_orders(created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sale_orders_no ON sale_orders(order_no)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_inventory_records_date ON inventory_records(created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_daily_settlements_date ON daily_settlements(settlement_date)')

        cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO users (username, password, real_name, role)
                VALUES ('admin', 'admin123', '管理员', 'admin')
            ''')

        self._conn.commit()

    @contextmanager
    def get_cursor(self):
        cursor = self._conn.cursor()
        try:
            yield cursor
            self._conn.commit()
        except Exception as e:
            self._conn.rollback()
            raise e

    def execute(self, sql, params=None):
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            return cursor

    def fetchone(self, sql, params=None):
        cursor = self.execute(sql, params)
        return cursor.fetchone()

    def fetchall(self, sql, params=None):
        cursor = self.execute(sql, params)
        return cursor.fetchall()

    def lastrowid(self):
        return self._conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    def backup(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(BACKUP_DIR, f"backup_{timestamp}.db")
        source_conn = sqlite3.connect(DB_PATH)
        backup_conn = sqlite3.connect(backup_file)
        with backup_conn:
            source_conn.backup(backup_conn)
        backup_conn.close()
        source_conn.close()
        return backup_file

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None


def get_db():
    return DatabaseManager()
