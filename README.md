# Trendy Threads - Online Fashion Store

A full-featured Flask-based clothing e-commerce website with Landing Page, User Side, Admin Panel, and eSewa sandbox payment simulation.

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.8+
- pip

### 2. Install Dependencies

```bash
cd trendy_threads
pip install -r requirements.txt
```

### 3. Run the Application

```bash
python app.py
```

The app will:

- Auto-create the SQLite database (`instance/trendy_threads.db`)
- Pre-populate 20 products, 6 categories, and test accounts
- Start the Flask development server at http://127.0.0.1:5000

---

## 🔐 Login Credentials

| Role  | Email                   | Password |
| ----- | ----------------------- | -------- |
| Admin | admin@trendythreads.com | admin123 |
| User  | user@trendythreads.com  | user123  |

---

## 🌐 Pages & URLs

| Page             | URL               |
| ---------------- | ----------------- |
| Landing          | /                 |
| Shop             | /products         |
| Login            | /login            |
| Register         | /register         |
| User Dashboard   | /dashboard        |
| Profile          | /profile          |
| Cart             | /cart             |
| Orders           | /orders           |
| Admin Dashboard  | /admin            |
| Admin Products   | /admin/products   |
| Admin Categories | /admin/categories |
| Admin Orders     | /admin/orders     |
| Admin Users      | /admin/users      |

---

## 📁 Project Structure

```
trendy_threads/
├── app.py                    # Main Flask app + all routes
├── config.py                 # Configuration
├── requirements.txt
├── README.md
├── instance/
│   └── trendy_threads.db     # SQLite database (auto-created)
├── models/
│   └── models.py             # SQLAlchemy models
├── templates/
│   ├── components/           # Shared navbar, footer, base
│   ├── landing/              # Public pages
│   ├── auth/                 # Login, Register
│   ├── user/                 # User pages
│   └── admin/                # Admin panel
└── static/
    ├── css/                  # Stylesheets
    ├── js/                   # JavaScript
    ├── images/products/      # 20 pre-loaded product images
    └── uploads/products/     # Admin-uploaded images
```

---

## 🛒 Features

### Landing Page

- Hero carousel with CTAs
- Featured products showcase
- Category cards
- Newsletter subscription
- Footer with social links, external shop links, eSewa button

### User Features

- Register / Login with password hashing
- Dashboard with order history
- Profile editing (username, email, password)
- Product listing with search & category filter
- Pagination
- Product detail page
- Session-based shopping cart (add, update, remove)
- eSewa Sandbox payment simulation
- Order history & order detail

### Admin Panel

- Protected routes (admin only)
- Dashboard with stats: Users, Orders, Products, Revenue
- Full CRUD: Products, Categories, Orders, Users
- Product image upload (file type & size validation)
- Order status management

---

## 💳 eSewa Payment Simulation

The checkout uses a simulated eSewa sandbox flow:

1. Add items to cart
2. Go to Checkout → Place Order with eSewa
3. Use pre-filled sandbox credentials
4. Click "Get OTP" → Enter `123456`
5. Click Pay → Order is created with "paid" status

**No real money is charged.** This is a UI simulation only.

---

## 🖼️ Uploading Product Images (Admin)

1. Login as admin → Admin Panel → Products → Add/Edit Product
2. Upload image (JPG, PNG, GIF, WEBP — max 5MB)
3. Uploaded images are stored in `static/uploads/products/`

---

## 🗄️ Database

The app uses SQLite via Flask-SQLAlchemy. Tables:

- `users` — User accounts
- `categories` — Product categories
- `products` — Clothing items
- `orders` — Customer orders
- `order_items` — Order line items (bridge table)

Database is auto-created and seeded when you run `python app.py`.

---

## 🔧 Configuration

Edit `config.py` to change:

- `SECRET_KEY` — Flask session secret
- `SQLALCHEMY_DATABASE_URI` — Switch to PostgreSQL/MySQL
- `MAX_CONTENT_LENGTH` — Upload size limit (default 5MB)
