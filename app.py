from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import uuid
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'mobisaura_secret_2024_!@#'
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

DB_PATH = 'mobis_aura.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        price REAL NOT NULL,
        category TEXT NOT NULL,
        image TEXT,
        featured INTEGER DEFAULT 0,
        available INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS testimonials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        message TEXT NOT NULL,
        rating INTEGER DEFAULT 5,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS inquiries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        message TEXT NOT NULL,
        status TEXT DEFAULT 'new',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    # Default admin
    existing = c.execute("SELECT id FROM admin WHERE username='admin'").fetchone()
    if not existing:
        c.execute("INSERT INTO admin (username, password) VALUES (?, ?)",
                  ('admin', generate_password_hash('Mobis@2024')))
    # Sample testimonials
    count = c.execute("SELECT COUNT(*) FROM testimonials").fetchone()[0]
    if count == 0:
        testimonials = [
            ('Adaeze O.', 'My Asoebi dress was absolutely stunning! I got so many compliments. Mobi\'s Aura truly stitches dreams into reality.', 5),
            ('Funke A.', 'The corporate wear they made for me is top-notch. Perfect fit, premium fabric. I\'ll definitely order again!', 5),
            ('Grace N.', 'My kids\' outfits were so beautifully made. The attention to detail is unmatched. Highly recommend!', 5),
        ]
        c.executemany("INSERT INTO testimonials (name, message, rating) VALUES (?, ?, ?)", testimonials)
    conn.commit()
    conn.close()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_logged_in' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

# ─── PUBLIC ROUTES ────────────────────────────────────────────────────────────

@app.route('/')
def index():
    conn = get_db()
    featured = conn.execute("SELECT * FROM products WHERE featured=1 AND available=1 ORDER BY created_at DESC LIMIT 6").fetchall()
    testimonials = conn.execute("SELECT * FROM testimonials ORDER BY created_at DESC LIMIT 3").fetchall()
    conn.close()
    return render_template('index.html', featured=featured, testimonials=testimonials)

@app.route('/catalogue')
def catalogue():
    category = request.args.get('category', 'all')
    search = request.args.get('search', '')
    conn = get_db()
    if category == 'all' and not search:
        products = conn.execute("SELECT * FROM products WHERE available=1 ORDER BY created_at DESC").fetchall()
    elif category != 'all' and not search:
        products = conn.execute("SELECT * FROM products WHERE available=1 AND category=? ORDER BY created_at DESC", (category,)).fetchall()
    elif search:
        products = conn.execute("SELECT * FROM products WHERE available=1 AND (name LIKE ? OR description LIKE ?) ORDER BY created_at DESC",
                                (f'%{search}%', f'%{search}%')).fetchall()
    categories = conn.execute("SELECT DISTINCT category FROM products WHERE available=1").fetchall()
    conn.close()
    return render_template('catalogue.html', products=products, categories=categories, current_category=category, search=search)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    related = conn.execute("SELECT * FROM products WHERE category=? AND id!=? AND available=1 LIMIT 4",
                           (product['category'], product_id)).fetchall() if product else []
    conn.close()
    if not product:
        return redirect(url_for('catalogue'))
    return render_template('product_detail.html', product=product, related=related)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        message = request.form.get('message')
        conn = get_db()
        conn.execute("INSERT INTO inquiries (name, email, phone, message) VALUES (?, ?, ?, ?)",
                     (name, email, phone, message))
        conn.commit()
        conn.close()
        flash('Thank you! We\'ll get back to you shortly.', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html')

# ─── ADMIN ROUTES ─────────────────────────────────────────────────────────────

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        conn = get_db()
        admin = conn.execute("SELECT * FROM admin WHERE username=?", (username,)).fetchone()
        conn.close()
        if admin and check_password_hash(admin['password'], password):
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials.', 'error')
    return render_template('admin/login.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('admin_login'))

@app.route('/admin')
@login_required
def admin_dashboard():
    conn = get_db()
    total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    total_inquiries = conn.execute("SELECT COUNT(*) FROM inquiries").fetchone()[0]
    new_inquiries = conn.execute("SELECT COUNT(*) FROM inquiries WHERE status='new'").fetchone()[0]
    total_testimonials = conn.execute("SELECT COUNT(*) FROM testimonials").fetchone()[0]
    recent_inquiries = conn.execute("SELECT * FROM inquiries ORDER BY created_at DESC LIMIT 5").fetchall()
    recent_products = conn.execute("SELECT * FROM products ORDER BY created_at DESC LIMIT 5").fetchall()
    conn.close()
    return render_template('admin/dashboard.html',
                           total_products=total_products,
                           total_inquiries=total_inquiries,
                           new_inquiries=new_inquiries,
                           total_testimonials=total_testimonials,
                           recent_inquiries=recent_inquiries,
                           recent_products=recent_products)

@app.route('/admin/products')
@login_required
def admin_products():
    conn = get_db()
    products = conn.execute("SELECT * FROM products ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template('admin/products.html', products=products)

@app.route('/admin/products/add', methods=['GET', 'POST'])
@login_required
def admin_add_product():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price', 0))
        category = request.form.get('category')
        featured = 1 if request.form.get('featured') else 0
        available = 1 if request.form.get('available') else 0
        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                image_filename = f"{uuid.uuid4().hex}.{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
        conn = get_db()
        conn.execute("INSERT INTO products (name, description, price, category, image, featured, available) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (name, description, price, category, image_filename, featured, available))
        conn.commit()
        conn.close()
        flash('Product added successfully!', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin/product_form.html', product=None)

@app.route('/admin/products/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_product(product_id):
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price', 0))
        category = request.form.get('category')
        featured = 1 if request.form.get('featured') else 0
        available = 1 if request.form.get('available') else 0
        image_filename = product['image']
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                image_filename = f"{uuid.uuid4().hex}.{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
        conn.execute("UPDATE products SET name=?, description=?, price=?, category=?, image=?, featured=?, available=? WHERE id=?",
                     (name, description, price, category, image_filename, featured, available, product_id))
        conn.commit()
        conn.close()
        flash('Product updated!', 'success')
        return redirect(url_for('admin_products'))
    conn.close()
    return render_template('admin/product_form.html', product=product)

@app.route('/admin/products/delete/<int:product_id>', methods=['POST'])
@login_required
def admin_delete_product(product_id):
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if product and product['image']:
        img_path = os.path.join(app.config['UPLOAD_FOLDER'], product['image'])
        if os.path.exists(img_path):
            os.remove(img_path)
    conn.execute("DELETE FROM products WHERE id=?", (product_id,))
    conn.commit()
    conn.close()
    flash('Product removed.', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/inquiries')
@login_required
def admin_inquiries():
    conn = get_db()
    inquiries = conn.execute("SELECT * FROM inquiries ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template('admin/inquiries.html', inquiries=inquiries)

@app.route('/admin/inquiries/status/<int:inquiry_id>', methods=['POST'])
@login_required
def update_inquiry_status(inquiry_id):
    status = request.form.get('status')
    conn = get_db()
    conn.execute("UPDATE inquiries SET status=? WHERE id=?", (status, inquiry_id))
    conn.commit()
    conn.close()
    flash('Inquiry updated.', 'success')
    return redirect(url_for('admin_inquiries'))

@app.route('/admin/testimonials')
@login_required
def admin_testimonials():
    conn = get_db()
    testimonials = conn.execute("SELECT * FROM testimonials ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template('admin/testimonials.html', testimonials=testimonials)

@app.route('/admin/testimonials/add', methods=['POST'])
@login_required
def admin_add_testimonial():
    name = request.form.get('name')
    message = request.form.get('message')
    rating = int(request.form.get('rating', 5))
    conn = get_db()
    conn.execute("INSERT INTO testimonials (name, message, rating) VALUES (?, ?, ?)", (name, message, rating))
    conn.commit()
    conn.close()
    flash('Testimonial added!', 'success')
    return redirect(url_for('admin_testimonials'))

@app.route('/admin/testimonials/delete/<int:tid>', methods=['POST'])
@login_required
def admin_delete_testimonial(tid):
    conn = get_db()
    conn.execute("DELETE FROM testimonials WHERE id=?", (tid,))
    conn.commit()
    conn.close()
    flash('Testimonial removed.', 'success')
    return redirect(url_for('admin_testimonials'))

@app.route('/admin/settings', methods=['GET', 'POST'])
@login_required
def admin_settings():
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm = request.form.get('confirm_password')
        if new_password and new_password == confirm:
            conn = get_db()
            conn.execute("UPDATE admin SET password=? WHERE username=?",
                         (generate_password_hash(new_password), session['admin_username']))
            conn.commit()
            conn.close()
            flash('Password updated successfully!', 'success')
        else:
            flash('Passwords do not match.', 'error')
    return render_template('admin/settings.html')

if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    init_db()
    app.run(debug=True, port=5000)
