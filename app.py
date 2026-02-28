import os
import json
from datetime import datetime
from flask import (Flask, render_template, request, redirect, url_for,
                   flash, session, jsonify, abort)
from flask_login import (LoginManager, login_user, logout_user,
                         login_required, current_user)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps

from config import Config
from models.models import db, User, Category, Product, Order, OrderItem

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def allowed_file(filename):
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS'])


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Admin access required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ─────────────── LANDING ───────────────

@app.route('/')
def landing():
    featured = Product.query.limit(8).all()
    categories = Category.query.all()
    return render_template('landing/index.html', featured=featured, categories=categories)


@app.route('/about')
def about():
    return render_template('landing/about.html')


@app.route('/contact')
def contact():
    return render_template('landing/contact.html')


@app.route('/support')
def support():
    return render_template('landing/support.html')


# ─────────────── AUTH ───────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('user_dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('auth/register.html')
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
            return render_template('auth/register.html')

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('auth/register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('user_dashboard'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('user_dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('landing'))


# ─────────────── USER ───────────────

@app.route('/dashboard')
@login_required
def user_dashboard():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).limit(5).all()
    return render_template('user/dashboard.html', orders=orders)


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_profile':
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip()
            existing = User.query.filter_by(username=username).first()
            if existing and existing.id != current_user.id:
                flash('Username already taken.', 'danger')
            else:
                current_user.username = username
                current_user.email = email
                db.session.commit()
                flash('Profile updated.', 'success')
        elif action == 'change_password':
            old_pw = request.form.get('old_password', '')
            new_pw = request.form.get('new_password', '')
            confirm = request.form.get('confirm_password', '')
            if not check_password_hash(current_user.password_hash, old_pw):
                flash('Old password incorrect.', 'danger')
            elif new_pw != confirm:
                flash('New passwords do not match.', 'danger')
            else:
                current_user.password_hash = generate_password_hash(new_pw)
                db.session.commit()
                flash('Password changed successfully.', 'success')
    return render_template('user/profile.html')


@app.route('/products')
def products():
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category', None, type=int)
    search = request.args.get('search', '')
    query = Product.query
    if category_id:
        query = query.filter_by(category_id=category_id)
    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    products_page = query.paginate(page=page, per_page=12, error_out=False)
    categories = Category.query.all()
    return render_template('user/products.html', products=products_page,
                           categories=categories, search=search, category_id=category_id)


@app.route('/products/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    related = Product.query.filter_by(category_id=product.category_id).filter(Product.id != product_id).limit(4).all()
    return render_template('user/product_detail.html', product=product, related=related)


# ─── CART (session-based) ───

def get_cart():
    return session.get('cart', {})


def save_cart(cart):
    session['cart'] = cart
    session.modified = True


@app.route('/cart')
def cart():
    cart = get_cart()
    items = []
    total = 0
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if product:
            subtotal = product.price * qty
            items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})
            total += subtotal
    return render_template('user/cart.html', items=items, total=total)


@app.route('/cart/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    qty = int(request.form.get('quantity', 1))
    cart = get_cart()
    pid = str(product_id)
    cart[pid] = cart.get(pid, 0) + qty
    if cart[pid] > product.stock:
        cart[pid] = product.stock
    save_cart(cart)
    flash(f'{product.name} added to cart!', 'success')
    return redirect(request.referrer or url_for('products'))


@app.route('/cart/update/<int:product_id>', methods=['POST'])
def update_cart(product_id):
    qty = int(request.form.get('quantity', 1))
    cart = get_cart()
    pid = str(product_id)
    if qty <= 0:
        cart.pop(pid, None)
    else:
        cart[pid] = qty
    save_cart(cart)
    flash('Cart updated.', 'info')
    return redirect(url_for('cart'))


@app.route('/cart/remove/<int:product_id>')
def remove_from_cart(product_id):
    cart = get_cart()
    cart.pop(str(product_id), None)
    save_cart(cart)
    flash('Item removed from cart.', 'info')
    return redirect(url_for('cart'))


# ─── CHECKOUT / PAYMENT ───

@app.route('/checkout')
@login_required
def checkout():
    cart = get_cart()
    if not cart:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('cart'))
    items = []
    total = 0
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if product:
            subtotal = product.price * qty
            items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})
            total += subtotal
    return render_template('user/checkout.html', items=items, total=total)


@app.route('/payment/esewa', methods=['POST'])
@login_required
def esewa_payment():
    cart = get_cart()
    if not cart:
        return redirect(url_for('cart'))
    total = sum(
        Product.query.get(int(pid)).price * qty
        for pid, qty in cart.items()
        if Product.query.get(int(pid))
    )
    return render_template('user/esewa_payment.html', total=total)


@app.route('/payment/success')
@login_required
def payment_success():
    cart = get_cart()
    if not cart:
        return redirect(url_for('user_dashboard'))

    order = Order(user_id=current_user.id, status='paid')
    total = 0
    db.session.add(order)
    db.session.flush()

    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if product:
            item = OrderItem(order_id=order.id, product_id=product.id,
                             quantity=qty, price=product.price)
            db.session.add(item)
            total += product.price * qty
            product.stock = max(0, product.stock - qty)

    order.total_amount = total
    db.session.commit()
    session.pop('cart', None)
    flash(f'Payment successful! Order #{order.id} placed.', 'success')
    return render_template('user/payment_success.html', order=order)


@app.route('/orders')
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('user/orders.html', orders=user_orders)


@app.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    return render_template('user/order_detail.html', order=order)


# ─────────────── ADMIN ───────────────

@app.route('/admin')
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_orders = Order.query.count()
    total_products = Product.query.count()
    revenue = db.session.query(db.func.sum(Order.total_amount)).filter_by(status='paid').scalar() or 0
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    return render_template('admin/dashboard.html',
                           total_users=total_users, total_orders=total_orders,
                           total_products=total_products, revenue=revenue,
                           recent_orders=recent_orders)


# ── Admin Products ──

@app.route('/admin/products')
@admin_required
def admin_products():
    products = Product.query.all()
    return render_template('admin/products.html', products=products)


@app.route('/admin/products/add', methods=['GET', 'POST'])
@admin_required
def admin_add_product():
    categories = Category.query.all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '')
        price = float(request.form.get('price', 0))
        stock = int(request.form.get('stock', 0))
        category_id = int(request.form.get('category_id'))
        image_filename = None

        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            image_filename = 'uploads/products/' + filename

        product = Product(name=name, description=description, price=price,
                          stock=stock, category_id=category_id, image=image_filename)
        db.session.add(product)
        db.session.commit()
        flash('Product added.', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin/product_form.html', categories=categories, product=None)


@app.route('/admin/products/edit/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    categories = Category.query.all()
    if request.method == 'POST':
        product.name = request.form.get('name', '').strip()
        product.description = request.form.get('description', '')
        product.price = float(request.form.get('price', 0))
        product.stock = int(request.form.get('stock', 0))
        product.category_id = int(request.form.get('category_id'))

        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            product.image = 'uploads/products/' + filename

        db.session.commit()
        flash('Product updated.', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin/product_form.html', categories=categories, product=product)


@app.route('/admin/products/delete/<int:product_id>', methods=['POST'])
@admin_required
def admin_delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted.', 'success')
    return redirect(url_for('admin_products'))


# ── Admin Categories ──

@app.route('/admin/categories')
@admin_required
def admin_categories():
    categories = Category.query.all()
    return render_template('admin/categories.html', categories=categories)


@app.route('/admin/categories/add', methods=['GET', 'POST'])
@admin_required
def admin_add_category():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '')
        if Category.query.filter_by(name=name).first():
            flash('Category already exists.', 'danger')
        else:
            cat = Category(name=name, description=description)
            db.session.add(cat)
            db.session.commit()
            flash('Category added.', 'success')
            return redirect(url_for('admin_categories'))
    return render_template('admin/category_form.html', category=None)


@app.route('/admin/categories/edit/<int:cat_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_category(cat_id):
    category = Category.query.get_or_404(cat_id)
    if request.method == 'POST':
        category.name = request.form.get('name', '').strip()
        category.description = request.form.get('description', '')
        db.session.commit()
        flash('Category updated.', 'success')
        return redirect(url_for('admin_categories'))
    return render_template('admin/category_form.html', category=category)


@app.route('/admin/categories/delete/<int:cat_id>', methods=['POST'])
@admin_required
def admin_delete_category(cat_id):
    category = Category.query.get_or_404(cat_id)
    db.session.delete(category)
    db.session.commit()
    flash('Category deleted.', 'success')
    return redirect(url_for('admin_categories'))


# ── Admin Orders ──

@app.route('/admin/orders')
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)


@app.route('/admin/orders/<int:order_id>', methods=['GET', 'POST'])
@admin_required
def admin_order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if request.method == 'POST':
        order.status = request.form.get('status', order.status)
        db.session.commit()
        flash('Order status updated.', 'success')
        return redirect(url_for('admin_orders'))
    return render_template('admin/order_detail.html', order=order)


@app.route('/admin/orders/delete/<int:order_id>', methods=['POST'])
@admin_required
def admin_delete_order(order_id):
    order = Order.query.get_or_404(order_id)
    for item in order.items:
        db.session.delete(item)
    db.session.delete(order)
    db.session.commit()
    flash('Order deleted.', 'success')
    return redirect(url_for('admin_orders'))


# ── Admin Users ──

@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)


@app.route('/admin/users/edit/<int:user_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_user(user_id):
    user = User.query.get_or_404(user_id)
    if request.method == 'POST':
        user.username = request.form.get('username', '').strip()
        user.email = request.form.get('email', '').strip()
        user.is_admin = bool(request.form.get('is_admin'))
        db.session.commit()
        flash('User updated.', 'success')
        return redirect(url_for('admin_users'))
    return render_template('admin/user_form.html', user=user)


@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('Cannot delete yourself.', 'danger')
        return redirect(url_for('admin_users'))
    db.session.delete(user)
    db.session.commit()
    flash('User deleted.', 'success')
    return redirect(url_for('admin_users'))


# ─────────────── INIT DB ───────────────

def init_db():
    with app.app_context():
        db.create_all()

        # Admin user
        if not User.query.filter_by(email='admin@trendythreads.com').first():
            admin = User(
                username='admin',
                email='admin@trendythreads.com',
                password_hash=generate_password_hash('admin123'),
                is_admin=True
            )
            db.session.add(admin)

        # Test user
        if not User.query.filter_by(email='user@trendythreads.com').first():
            user = User(
                username='testuser',
                email='user@trendythreads.com',
                password_hash=generate_password_hash('user123')
            )
            db.session.add(user)

        db.session.commit()

        # Categories
        categories_data = [
            ('Shirts', 'Casual and formal shirts for every occasion'),
            ('Jeans', 'Denim jeans in various cuts and washes'),
            ('Jackets', 'Stylish jackets for all seasons'),
            ('Hoodies', 'Comfortable hoodies and sweatshirts'),
            ('T-Shirts', 'Everyday t-shirts in all styles'),
            ('Pants', 'Trousers and casual pants'),
        ]
        cats = {}
        for name, desc in categories_data:
            if not Category.query.filter_by(name=name).first():
                cat = Category(name=name, description=desc)
                db.session.add(cat)
                db.session.flush()
            cats[name] = Category.query.filter_by(name=name).first()
        db.session.commit()

        # Refresh cats
        for name, _ in categories_data:
            cats[name] = Category.query.filter_by(name=name).first()

        # 20 Products
        products_data = [
            ('Blue Denim Shirt', 'Classic blue denim shirt, perfect for casual outings.', 25.0, 50, cats['Shirts'], 'blue_denim_shirt.jpg'),
            ('White Oxford Shirt', 'Crisp white Oxford shirt for formal occasions.', 35.0, 40, cats['Shirts'], 'white_oxford_shirt.jpg'),
            ('Plaid Flannel Shirt', 'Cozy flannel shirt in classic plaid pattern.', 30.0, 35, cats['Shirts'], 'plaid_flannel_shirt.jpg'),
            ('Black Slim Jeans', 'Slim-fit black jeans for a modern look.', 55.0, 60, cats['Jeans'], 'black_slim_jeans.jpg'),
            ('Blue Straight Jeans', 'Classic straight-cut blue denim jeans.', 50.0, 45, cats['Jeans'], 'blue_straight_jeans.jpg'),
            ('Ripped Skinny Jeans', 'Trendy ripped skinny jeans.', 65.0, 30, cats['Jeans'], 'ripped_skinny_jeans.jpg'),
            ('Black Leather Jacket', 'Premium black leather jacket.', 120.0, 20, cats['Jackets'], 'black_leather_jacket.jpg'),
            ('Denim Jacket', 'Classic denim jacket in medium wash.', 75.0, 25, cats['Jackets'], 'denim_jacket.jpg'),
            ('Bomber Jacket', 'Stylish bomber jacket with ribbed cuffs.', 90.0, 15, cats['Jackets'], 'bomber_jacket.jpg'),
            ('Grey Pullover Hoodie', 'Super soft grey pullover hoodie.', 45.0, 55, cats['Hoodies'], 'grey_pullover_hoodie.jpg'),
            ('Black Zip Hoodie', 'Full-zip black hoodie with kangaroo pockets.', 50.0, 40, cats['Hoodies'], 'black_zip_hoodie.jpg'),
            ('Graphic Print Hoodie', 'Trendy graphic print hoodie.', 55.0, 30, cats['Hoodies'], 'graphic_print_hoodie.jpg'),
            ('Plain White T-Shirt', 'Essential plain white crew-neck t-shirt.', 15.0, 100, cats['T-Shirts'], 'plain_white_tshirt.jpg'),
            ('Graphic Tee', 'Cool graphic print t-shirt.', 20.0, 80, cats['T-Shirts'], 'graphic_tee.jpg'),
            ('Striped T-Shirt', 'Classic navy and white striped t-shirt.', 18.0, 70, cats['T-Shirts'], 'striped_tshirt.jpg'),
            ('V-Neck T-Shirt', 'Comfortable V-neck t-shirt in multiple colors.', 17.0, 90, cats['T-Shirts'], 'vneck_tshirt.jpg'),
            ('Khaki Chinos', 'Smart khaki chino pants.', 45.0, 50, cats['Pants'], 'khaki_chinos.jpg'),
            ('Black Jogger Pants', 'Comfortable black jogger pants.', 40.0, 60, cats['Pants'], 'black_jogger_pants.jpg'),
            ('Cargo Pants', 'Utility cargo pants with multiple pockets.', 55.0, 35, cats['Pants'], 'cargo_pants.jpg'),
            ('Linen Trousers', 'Lightweight linen trousers for summer.', 50.0, 40, cats['Pants'], 'linen_trousers.jpg'),
        ]

        for name, desc, price, stock, cat, img in products_data:
            if not Product.query.filter_by(name=name).first():
                p = Product(name=name, description=desc, price=price, stock=stock,
                            category_id=cat.id, image='images/products/' + img)
                db.session.add(p)

        db.session.commit()
        print("Database initialized successfully!")


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
