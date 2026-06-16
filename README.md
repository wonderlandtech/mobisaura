# Mobi's Aura Website

A professional fashion brand website built with Flask, Bootstrap, HTML, CSS.

## Setup Instructions

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the app
```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## Admin Panel

URL: http://localhost:5000/admin/login

**Default Credentials:**
- Username: `admin`
- Password: `Mobis@2024`

> ⚠️ Change your password immediately after first login via Settings.

---

## Admin Features

- **Dashboard** — Overview stats (products, inquiries, testimonials)
- **Products** — Add, edit, delete catalogue items with images, price, category, featured flag
- **Inquiries** — View customer messages, update status (new / read / done)
- **Testimonials** — Add and remove client reviews shown on homepage
- **Settings** — Change admin password

---

## Public Pages

- `/` — Homepage with hero, featured products, testimonials
- `/catalogue` — Full product catalogue with category filter + search
- `/product/<id>` — Product detail with WhatsApp order button
- `/about` — Brand story and services
- `/contact` — Contact form (submissions saved to DB)

---

## Color Palette

| Name | Hex |
|---|---|
| Royal Blue | `#0d1b6e` |
| Royal Dark | `#081044` |
| Gold | `#C9A84C` |
| White | `#ffffff` |

---

## File Structure

```
mobis_aura/
├── app.py                  # Flask application
├── requirements.txt
├── mobis_aura.db           # SQLite database (auto-created)
├── static/
│   ├── css/main.css
│   ├── js/main.js
│   ├── images/             # Brand images
│   └── uploads/            # Product images (uploaded via admin)
└── templates/
    ├── base.html
    ├── index.html
    ├── catalogue.html
    ├── product_detail.html
    ├── about.html
    ├── contact.html
    └── admin/
        ├── base.html
        ├── login.html
        ├── dashboard.html
        ├── products.html
        ├── product_form.html
        ├── inquiries.html
        ├── testimonials.html
        └── settings.html
```
