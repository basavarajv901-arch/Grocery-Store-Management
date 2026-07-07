# 🛒 GroceryPro v2 — Smart Grocery Store Management System

> A full-featured, professional-grade Grocery Store Management System built with **Python Flask** and **SQLite**. Designed for academic submission with advanced features across billing, inventory, analytics, and store operations.

---

## 📋 Project Overview

**GroceryPro v2** is a web-based Point-of-Sale (POS) and inventory management system for grocery stores. It supports multi-role users, real-time billing with GST calculations, customer loyalty programs, supplier management, purchase orders, returns processing, and comprehensive sales analytics — all in a modern dark-sidebar UI with full dark mode support.

---

## 🚀 Features at a Glance

### 🔐 Authentication & Role Management
| Role | Permissions |
|------|-------------|
| **Admin** | Full access — users, products, suppliers, reports, settings |
| **Manager** | Products, suppliers, purchase orders, reports |
| **Staff** | Billing, customer lookup, view products |

### 🧾 Billing & Point of Sale
- **Camera Barcode Scanner** — uses browser BarcodeDetector API (Chrome)
- **Manual barcode lookup** — type barcode and press Enter
- **Category filter tabs** — filter products by category instantly
- **Product image cards** — emoji + custom color per product
- **GST calculation** — per-product GST (0%, 5%, 12%, 18%, 28%)
- **Flat or % discount** on subtotal
- **Customer loyalty points** — earn 1 pt per ₹100 spent, redeem at ₹0.10/pt
- **Payment methods** — Cash, UPI, Card, Credit
- **Bill notes** — optional notes per transaction
- **Stock validation** — prevents billing expired or out-of-stock items

### 📱 Bill Sharing
- **WhatsApp** — direct link to customer's number
- **SMS** — opens native SMS app
- **Copy link** — shareable invoice URL
- **Email** — pre-composed invoice email
- **QR Code** — customer scans to view invoice on their phone

### 📦 Inventory Management
- Product cards with emoji + color-coded background
- Dual view: visual cards + detailed table
- Fields: Name, Barcode, Category, Brand, MRP, Selling Price, Cost Price, Stock, Unit, GST, HSN Code, Batch No, Manufacture Date, Expiry Date, Supplier
- Filter by category, expiry status, stock level
- Low-stock ribbon on product tiles
- Restock products directly from list or alerts page

### 👥 Customer Management
- Register customers with name, phone, email, address
- Track total spent, visit count, loyalty points
- Full bill history per customer
- Auto-lookup by phone number at billing
- Loyalty points auto-earned on every bill

### 🚚 Supplier Management
- Add/edit/delete suppliers with full contact details and GSTIN
- Link products to suppliers
- Track which products come from which supplier

### 📋 Purchase Orders
- Create POs linked to suppliers
- Add multiple products with quantity and unit cost
- Auto-calculate total order value
- Mark as Received → automatically updates product stock and cost price
- Status tracking: Pending → Ordered → Received

### ↩️ Returns & Refunds
- Process returns against a bill number or standalone
- Specify product, quantity, refund amount, reason
- Refund method: Cash, UPI, Store Credit
- Auto-restocks product on return approval

### 📈 Reports & Analytics
- Date-range filter
- Summary stats: Revenue, Bills, Avg Bill, GST Collected, Discounts
- **Line/Bar chart** — daily sales trend (Chart.js)
- **Doughnut chart** — payment method breakdown
- **Horizontal bar chart** — revenue by category
- Top 10 products table with progress bars
- Full bills table with all details
- **CSV Export** — download bills as spreadsheet

### 🔔 Alerts Dashboard
- Expired products list with action buttons
- Expiring-within-30-days list
- Low stock items with quick restock form
- Out-of-stock items

### 🕵️ Activity Log
- Every login, bill, product add/edit/delete, return, PO logged
- User, action, details, IP address, timestamp
- Viewable on Users page (Admin only)

### 🎨 UI/UX
- **Dark sidebar** navigation with collapse/expand
- **Dark mode** toggle (persisted in localStorage)
- **Responsive** — works on mobile and desktop
- Live clock in topbar
- Toast notifications for all actions
- Auto-dismiss flash messages
- Print-ready invoice (hides sidebar/topbar)
- Inter + JetBrains Mono fonts via Google Fonts

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.x + Flask 3.0 |
| Database | SQLite 3 (via built-in `sqlite3`) |
| Frontend | HTML5, CSS3 (custom design system), Vanilla JS |
| Charts | Chart.js 4.4 (CDN) |
| QR Code | QRCode.js (CDN) |
| Fonts | Google Fonts (Inter, JetBrains Mono) |
| Barcode Scan | Browser BarcodeDetector API |
| Sharing | WhatsApp wa.me API, SMS `sms:` URI |

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.8 or higher
- pip

### Steps

```bash
# 1. Clone or extract the project
cd grocypro_v2

# 2. Install dependencies (Flask only)
pip install -r requirements.txt

# 3. Run the application
python app.py
```

The app will start at: **http://localhost:5000**

> The database (`grocery.db`) is created automatically on first run with sample data.

---

## 🔑 Default Login Credentials

| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Manager | `manager` | `manager123` |
| Staff | `staff` | `staff123` |

---

## 📁 Project Structure

```
grocypro_v2/
├── app.py                  # Main Flask application (all routes + logic)
├── grocery.db              # SQLite database (auto-created)
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── static/
│   └── css/
│       └── style.css       # Complete design system (2000+ lines)
└── templates/
    ├── base.html           # Sidebar layout, topbar, dark mode
    ├── login.html          # Split-screen login page
    ├── dashboard.html      # Stats, charts, activity
    ├── billing.html        # POS billing with scanner
    ├── invoice.html        # Print-ready invoice + share
    ├── products.html       # Product listing (cards + table)
    ├── product_form.html   # Add/edit product
    ├── customers.html      # Customer list with loyalty
    ├── customer_detail.html # Customer profile + history
    ├── customer_form.html  # Add customer
    ├── suppliers.html      # Supplier cards
    ├── supplier_form.html  # Add/edit supplier
    ├── purchase_orders.html # PO list
    ├── create_po.html      # Create purchase order
    ├── view_po.html        # PO detail + receive
    ├── returns.html        # Returns log
    ├── create_return.html  # Process return
    ├── alerts.html         # Expiry + stock alerts
    ├── reports.html        # Analytics + charts + export
    ├── users.html          # User management + activity log
    └── user_form.html      # Add/edit user
```

---

## 🗄️ Database Schema

| Table | Description |
|-------|-------------|
| `users` | Login accounts with roles |
| `products` | Inventory with pricing, dates, supplier link |
| `customers` | Registered customers + loyalty |
| `bills` | Sales transactions |
| `bill_items` | Line items per bill |
| `suppliers` | Supplier master data |
| `purchase_orders` | POs linked to suppliers |
| `purchase_order_items` | Line items per PO |
| `returns` | Return/refund records |
| `activity_log` | Audit trail of all actions |

---

## 🎯 Academic Highlights

This project demonstrates:
- ✅ Full CRUD operations across 6+ entities
- ✅ Relational database with foreign keys and joins
- ✅ Role-based access control (RBAC)
- ✅ RESTful API endpoints (barcode, search, customer lookup)
- ✅ Session management and secure password hashing (SHA-256)
- ✅ Inventory management with stock tracking
- ✅ Financial calculations (GST, discounts, loyalty)
- ✅ Data visualization (Chart.js — line, bar, doughnut)
- ✅ CSV data export
- ✅ Hardware integration (camera barcode scanner)
- ✅ Mobile sharing (WhatsApp, SMS, QR Code)
- ✅ Audit logging / activity trail
- ✅ Print-ready document generation (invoice)
- ✅ Responsive design + dark mode
- ✅ Transaction safety (rollback on stock errors)

---

## 👨‍💻 Developed By

**Student Project — The National College, Basavanagudi, Bangalore**
Department of Computer Science · Academic Year 2024–25

Built with ❤️ using Python Flask
