# Assam Crafts Vendor & Merchant API Documentation

> **Bearer Token Authentication Policy**:
> - **Bearer Token Expiry**: **Never Expires (Permanent)**
> - The Vendor Bearer token (`Authorization: Bearer <vendor_token>`) has **NO expiry time** and **never expires automatically**.
> - The token remains active indefinitely unless password is reset or rotated.

---

API for Vendor Registration
url: http://192.168.1.52:8000/api/vendor/register/
method: POST

params:
business_name: Kashmir Pashmina & Crafts
owner_name: Farooq Ahmed
email: merchant@crafts.in
phone: 9876543210
password: SellerSecure@2026
business_type: Manufacturer & Artisan
category: Handicrafts & Handlooms
address: 42 Heritage Arts Lane, Old City
city: Srinagar
state: Jammu and Kashmir
pincode: 190001
gst_number: 01AAAAA0000A1Z5
pan_number: ABCDE1234F
bank_name: HDFC Bank
account_number: 50100492817291
ifsc_code: HDFC0000123
gst_document: optional file
pan_document: optional file
id_proof: optional file

response:
{
  "success": true,
  "message": "Vendor registration submitted successfully! Your application is under compliance review.",
  "vendor_code": "VEND-15384",
  "status": "PENDING",
  "token": "123b48ab6ccd78e7a46b8971b9630599ed65db4ac3a21b5f56f66d9d666e69b6",
  "vendor": {
    "id": 4,
    "vendor_code": "VEND-15384",
    "business_name": "Kashmir Pashmina & Crafts",
    "owner_name": "Farooq Ahmed",
    "email": "merchant@crafts.in",
    "phone": "9876543210",
    "business_type": "Manufacturer & Artisan",
    "category": "Handicrafts & Handlooms",
    "status": "PENDING",
    "status_display": "Pending Approval",
    "rejection_reason": "",
    "gst_number": "01AAAAA0000A1Z5",
    "pan_number": "ABCDE1234F",
    "bank_name": "HDFC Bank",
    "account_number": "50100492817291",
    "ifsc_code": "HDFC0000123",
    "address": "42 Heritage Arts Lane, Old City",
    "city": "Srinagar",
    "state": "Jammu and Kashmir",
    "pincode": "190001",
    "created_at": "2026-10-16T11:39:27.821707+00:00"
  }
}

API for Vendor Login
url: http://192.168.1.52:8000/api/vendor/login/
method: POST

params:
username: merchant@crafts.in
password: SellerSecure@2026

response:
{
  "success": true,
  "message": "Login successful. Welcome back to your seller console, Kashmir Pashmina & Crafts!",
  "status": "APPROVED",
  "role": "VENDOR",
  "token": "123b48ab6ccd78e7a46b8971b9630599ed65db4ac3a21b5f56f66d9d666e69b6",
  "vendor": {
    "id": 4,
    "vendor_code": "VEND-15384",
    "business_name": "Kashmir Pashmina & Crafts",
    "owner_name": "Farooq Ahmed",
    "email": "merchant@crafts.in",
    "phone": "9876543210",
    "business_type": "Manufacturer & Artisan",
    "category": "Handicrafts & Handlooms",
    "status": "APPROVED",
    "status_display": "Approved"
  }
}

API for Vendor Application Status
url: http://192.168.1.52:8000/api/vendor/status/?code=VEND-15384
method: GET

response:
{
  "success": true,
  "vendor_code": "VEND-15384",
  "business_name": "Kashmir Pashmina & Crafts",
  "owner_name": "Farooq Ahmed",
  "status": "PENDING",
  "status_display": "Pending Approval",
  "rejection_reason": null,
  "submitted_at": "2026-10-16T11:39:27.821707+00:00",
  "updated_at": "2026-10-16T11:39:27.821733+00:00"
}

API for Get Vendor Profile
url: http://192.168.1.52:8000/api/vendor/profile/
method: GET

headers:
Authorization: Bearer edcdf99aed5acc14491cd5d376e9dba74b4661b2bc70da69c2082fd4cc3409f8

response:
{
  "success": true,
  "vendor": {
    "id": 6,
    "vendor_code": "VEND-85140",
    "business_name": "Kashmir Pashmina & Crafts",
    "owner_name": "Farooq Ahmed",
    "email": "merchant@crafts.in",
    "support_email": "support@crafts.in",
    "phone": "9876543210",
    "business_type": "Manufacturer & Artisan",
    "category": "Handicrafts & Handlooms",
    "store_description": "Finest handwoven Pashmina shawls, artisanal stoles, and traditional Kashmiri handicrafts.",
    "store_logo": "http://192.168.1.52:8000/media/vendor_documents/logos/store_logo.png",
    "store_banner": "http://192.168.1.52:8000/media/vendor_documents/banners/banner.png",
    "status": "APPROVED",
    "status_display": "Approved",
    "rejection_reason": "",
    "gst_number": "01AAAAA0000A1Z5",
    "pan_number": "ABCDE1234F",
    "bank_name": "HDFC Bank",
    "account_number": "50100492817291",
    "ifsc_code": "HDFC0000123",
    "address": "42 Heritage Arts Lane, Old City",
    "city": "Srinagar",
    "state": "Jammu and Kashmir",
    "pincode": "190001",
    "gst_document": "http://192.168.1.52:8000/media/vendor_documents/gst/gst_cert.pdf",
    "pan_document": "http://192.168.1.52:8000/media/vendor_documents/pan/pan_card.pdf",
    "id_proof": "http://192.168.1.52:8000/media/vendor_documents/id_proof/aadhar.pdf",
    "created_at": "2026-10-16T12:25:29.774120+00:00",
    "updated_at": "2026-10-16T12:25:31.709323+00:00"
  }
}

API for Update Vendor Profile
url: http://192.168.1.52:8000/api/vendor/profile/
method: POST

headers:
Authorization: Bearer edcdf99aed5acc14491cd5d376e9dba74b4661b2bc70da69c2082fd4cc3409f8

params:
business_name: Kashmir Pashmina & Royal Silk Co.
owner_name: Farooq Ahmed
phone: 9876543210
support_email: support@crafts.in
store_description: Finest handwoven Pashmina shawls, artisanal stoles, and traditional Kashmiri handicrafts.
category: Handicrafts & Handlooms
business_type: Manufacturer & Artisan
address: 42 Heritage Arts Lane, Old City
city: Srinagar
state: Jammu and Kashmir
pincode: 190001
bank_name: State Bank of India
account_number: 30199482710
ifsc_code: SBIN0001234
gst_number: 01AAAAA0000A1Z5
pan_number: ABCDE1234F

response:
{
  "success": true,
  "message": "Store profile updated successfully",
  "vendor": {
    "id": 6,
    "vendor_code": "VEND-85140",
    "business_name": "Kashmir Pashmina & Royal Silk Co.",
    "owner_name": "Farooq Ahmed",
    "email": "merchant@crafts.in",
    "support_email": "support@crafts.in",
    "phone": "9876543210",
    "status": "APPROVED"
  }
}

API for Vendor Change Password
url: http://192.168.1.52:8000/api/vendor/profile/change-password/
method: POST

headers:
Authorization: Bearer edcdf99aed5acc14491cd5d376e9dba74b4661b2bc70da69c2082fd4cc3409f8

params:
current_password: SellerSecure@2026
new_password: BrandNewPassword@2026

response:
{
  "success": true,
  "message": "Password updated successfully. New token generated.",
  "token": "2681b2de4fc8d35174f795e7b9cf7646f39a7eeb62178e1eb2568bf9040377f7"
}

API for Vendor Logout
url: http://192.168.1.52:8000/api/vendor/logout/
method: POST

headers:
Authorization: Bearer 2681b2de4fc8d35174f795e7b9cf7646f39a7eeb62178e1eb2568bf9040377f7

response:
{
  "success": true,
  "message": "Vendor successfully logged out"
}

API for Vendor Create Category
url: http://192.168.1.52:8000/api/vendor/category/create/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
name: Handicrafts & Handlooms
status: ACTIVE

response:
{
  "success": true,
  "message": "Category created successfully",
  "category": {
    "id": 8,
    "vendor_id": 6,
    "vendor_name": "Kashmir Pashmina & Crafts",
    "name": "Handicrafts & Handlooms",
    "description": "",
    "image_url": null,
    "status": "ACTIVE",
    "products_count": 0
  }
}

API for Vendor List Categories
url: http://192.168.1.52:8000/api/vendor/category/list/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
status: ACTIVE (optional, filter by ACTIVE or INACTIVE)
search: Handicrafts (optional, search by name)

response:
{
  "success": true,
  "count": 1,
  "categories": [
    {
      "id": 8,
      "vendor_id": 6,
      "vendor_name": "Kashmir Pashmina & Crafts",
      "name": "Handicrafts & Handlooms",
      "description": "",
      "image_url": null,
      "status": "ACTIVE",
      "products_count": 0
    }
  ]
}

API for Vendor Get Category Details
url: http://192.168.1.52:8000/api/vendor/category/detail/8/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "category": {
    "id": 8,
    "vendor_id": 6,
    "vendor_name": "Kashmir Pashmina & Crafts",
    "name": "Handicrafts & Handlooms",
    "status": "ACTIVE"
  }
}

API for Vendor Update Category
url: http://192.168.1.52:8000/api/vendor/category/update/8/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
name: Handicrafts & Handlooms
status: INACTIVE

response:
{
  "success": true,
  "message": "Category updated successfully",
  "category": {
    "id": 8,
    "vendor_id": 6,
    "vendor_name": "Kashmir Pashmina & Crafts",
    "name": "Handicrafts & Handlooms",
    "status": "INACTIVE"
  }
}

API for Vendor Delete Category
url: http://192.168.1.52:8000/api/vendor/category/delete/8/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "message": "Category 'Handicrafts & Handlooms' (ID: 8) deleted successfully.",
  "category_id": 8
}

API for Create Product  
url: http://192.168.1.52:8000/api/vendor/product/create/  
method: POST  

headers:  
Authorization: Bearer <vendor_token> (optional, automatically scopes to authenticated merchant store)  
Content-Type: multipart/form-data (when uploading image file) or application/json  

params:  
name: Wireless Noise Cancelling Smart Watch Pro  
sku: WATCH-PRO-001 (optional, auto-generated unique if left blank)  
category_id: 2 (master category ID)  
price: 3499.00  
discount_price: 2999.00 (optional offer price)  
stock_quantity: 50  
low_stock_threshold: 10 (optional, default: 10 alert threshold)  
unit: Piece (optional, default: Piece)  
description: High-performance smartwatch featuring OLED display, health tracking, and 7-day battery life.  
status: ACTIVE (choices: ACTIVE, INACTIVE, OUT_OF_STOCK)  
image: [Upload binary image file, e.g. watch.jpg / png]  

response:  
```json
{
  "success": true,
  "message": "Product created successfully",
  "product": {
    "id": 1,
    "vendor_id": 7,
    "vendor_name": "Kashmir Pashmina & Crafts",
    "vendor_code": "VEND-94847",
    "category_id": 2,
    "category_name": "Electronics & Appliances",
    "name": "Wireless Noise Cancelling Smart Watch Pro",
    "sku": "WATCH-PRO-001",
    "description": "High-performance smartwatch featuring OLED display, health tracking, and 7-day battery life.",
    "price": 3499.0,
    "discount_price": 2999.0,
    "stock_quantity": 50,
    "low_stock_threshold": 10,
    "stock_status": "HEALTHY",
    "stock_valuation": 174950.0,
    "unit": "Piece",
    "image": "/media/products/smart_watch.png",
    "status": "ACTIVE",
    "is_approved": false,
    "created_at": "2026-10-17T05:12:37.568900+00:00",
    "updated_at": "2026-10-17T05:12:37.568922+00:00"
  }
}
```

---

API for List Products  
url: http://192.168.1.52:8000/api/vendor/product/list/  
method: GET  

headers:  
Authorization: Bearer <vendor_token> (optional, scopes product list to logged-in vendor)  

params:  
category_id: 2 (optional, filter by Category master ID)  
category: Electronics (optional, filter by Category master name)  
search: Watch (optional, search in product name, SKU, or description)  
status: ACTIVE (optional, filter by ACTIVE, INACTIVE, OUT_OF_STOCK)  
is_approved: true (optional, filter by true or false for Admin Approval status)  
min_price: 2000 (optional, filter minimum price)  
max_price: 4000 (optional, filter maximum price)  
in_stock: true (optional, filter items where stock_quantity > 0)  
ordering: -created_at (optional, choices: created_at, -created_at, price, -price, name, -name, stock_quantity, -stock_quantity)  

response:  
```json
{
  "success": true,
  "count": 1,
  "products": [
    {
      "id": 1,
      "vendor_id": 7,
      "vendor_name": "Kashmir Pashmina & Crafts",
      "vendor_code": "VEND-94847",
      "category_id": 2,
      "category_name": "Electronics & Appliances",
      "name": "Wireless Noise Cancelling Smart Watch Pro",
      "sku": "WATCH-PRO-001",
      "description": "High-performance smartwatch featuring OLED display, health tracking, and 7-day battery life.",
      "price": 3499.0,
      "discount_price": 2999.0,
      "stock_quantity": 50,
      "low_stock_threshold": 10,
      "stock_status": "HEALTHY",
      "stock_valuation": 174950.0,
      "unit": "Piece",
      "image": "/media/products/smart_watch.png",
      "status": "ACTIVE",
      "is_approved": true,
      "created_at": "2026-10-17T05:12:37.568900+00:00",
      "updated_at": "2026-10-17T05:12:37.568922+00:00"
    }
  ]
}
```

---

API for Get Product Details  
url: http://192.168.1.52:8000/api/vendor/product/detail/1/  
method: GET  

params:  
none  

response:  
```json
{
  "success": true,
  "product": {
    "id": 1,
    "vendor_id": 7,
    "vendor_name": "Kashmir Pashmina & Crafts",
    "vendor_code": "VEND-94847",
    "category_id": 2,
    "category_name": "Electronics & Appliances",
    "name": "Wireless Noise Cancelling Smart Watch Pro",
    "sku": "WATCH-PRO-001",
    "description": "High-performance smartwatch featuring OLED display, health tracking, and 7-day battery life.",
    "price": 3499.0,
    "discount_price": 2999.0,
    "stock_quantity": 50,
    "low_stock_threshold": 10,
    "stock_status": "HEALTHY",
    "stock_valuation": 174950.0,
    "unit": "Piece",
    "image": "/media/products/smart_watch.png",
    "status": "ACTIVE",
    "is_approved": true,
    "created_at": "2026-10-17T05:12:37.568900+00:00",
    "updated_at": "2026-10-17T05:12:37.568922+00:00"
  }
}
```
---

API for Update Product  
url: http://192.168.1.52:8000/api/vendor/product/update/1/  
method: POST  

headers:  
Authorization: Bearer <vendor_token>  
Content-Type: multipart/form-data (when uploading image file) or application/json  

params:  
price: 3199.00  
discount_price: 2799.00  
stock_quantity: 42  
low_stock_threshold: 10 (optional, update low stock alert threshold)  
description: Updated: Now includes 2 additional magnetic bands and 10-day battery.  
status: ACTIVE  
image: [optional, new binary image file to update product photo]  

response:  
```json
{
  "success": true,
  "message": "Product updated successfully",
  "product": {
    "id": 1,
    "vendor_id": 7,
    "vendor_name": "Kashmir Pashmina & Crafts",
    "vendor_code": "VEND-94847",
    "category_id": 2,
    "category_name": "Electronics & Appliances",
    "name": "Wireless Noise Cancelling Smart Watch Pro",
    "sku": "WATCH-PRO-001",
    "description": "Updated: Now includes 2 additional magnetic bands and 10-day battery.",
    "price": 3199.0,
    "discount_price": 2799.0,
    "stock_quantity": 42,
    "low_stock_threshold": 10,
    "stock_status": "HEALTHY",
    "stock_valuation": 134358.0,
    "unit": "Piece",
    "image": "/media/products/smart_watch.png",
    "status": "ACTIVE",
    "is_approved": true,
    "created_at": "2026-10-17T05:12:37.568900+00:00",
    "updated_at": "2026-10-17T05:12:37.603566+00:00"
  }
}
```

---

API for Delete Product  
url: http://192.168.1.52:8000/api/vendor/product/delete/1/  
method: POST  

params:  
none  

response:  
```json
{
  "success": true,
  "message": "Product 'Wireless Noise Cancelling Smart Watch Pro' (WATCH-PRO-001) deleted successfully.",
  "product_id": 1
}
```

---

API for Inventory Stock Summary  
url: http://192.168.1.52:8000/api/vendor/stock/summary/  
method: GET  

headers:  
Authorization: Bearer <vendor_token> (optional, scopes inventory KPIs to authenticated vendor)  

params:  
none  

response:  
```json
{
  "success": true,
  "summary": {
    "total_skus": 4,
    "total_units": 122,
    "healthy_count": 3,
    "low_stock_count": 0,
    "out_of_stock_count": 1,
    "total_valuation": 324278.0,
    "currency": "INR"
  }
}
```

---

API for Inventory Stock List  
url: http://192.168.1.52:8000/api/vendor/stock/list/  
method: GET  

headers:  
Authorization: Bearer <vendor_token> (optional, scopes inventory to logged-in vendor)  

params:  
level: low_stock (optional, choices: all, low_stock, out_of_stock, healthy)  
category_id: 2 (optional, filter by Category master ID)  
search: Plate (optional, search by product name or SKU)  
ordering: -stock_quantity (optional, choices: -stock_quantity, stock_quantity, -price, price)  

response:  
```json
{
  "success": true,
  "count": 1,
  "inventory": [
    {
      "product_id": 6,
      "name": "Jaipur Handcrafted Ceramic Dinner Plate",
      "sku": "STOCK-TEST-1234AB",
      "category_id": 2,
      "category_name": "Electronics & Appliances",
      "vendor_id": 7,
      "vendor_name": "Kashmir Pashmina & Crafts",
      "price": 499.0,
      "stock_quantity": 8,
      "low_stock_threshold": 10,
      "stock_status": "LOW_STOCK",
      "stock_valuation": 3992.0,
      "unit": "Piece",
      "image": null,
      "last_updated": "2026-10-17T07:11:16.890123+00:00"
    }
  ]
}
```

---

API for Adjust Inventory Stock  
url: http://192.168.1.52:8000/api/vendor/stock/update/6/  
method: POST  

headers:  
Authorization: Bearer <vendor_token> (optional)  

params:  
action: ADD (required, choices: ADD, SUBTRACT, SET)  
quantity: 20 (required, units to add/subtract or target count)  
movement_type: RESTOCK (optional, choices: RESTOCK, SALE, RETURN, DAMAGE, CORRECTION)  
reason: Received batch invoice #REC-8841 from supplier (optional)  
reference_id: PO-8841 (optional, purchase order / batch / receipt number)  
low_stock_threshold: 10 (optional, update reorder alert threshold)  

response:  
```json
{
  "success": true,
  "message": "Stock for 'Jaipur Handcrafted Ceramic Dinner Plate' adjusted from 30 to 50 units.",
  "product": {
    "id": 6,
    "vendor_id": 7,
    "vendor_name": "Kashmir Pashmina & Crafts",
    "name": "Jaipur Handcrafted Ceramic Dinner Plate",
    "sku": "STOCK-TEST-1234AB",
    "price": 499.0,
    "stock_quantity": 50,
    "low_stock_threshold": 10,
    "stock_status": "HEALTHY",
    "stock_valuation": 24950.0,
    "status": "ACTIVE"
  },
  "log": {
    "id": 1,
    "product_id": 6,
    "product_name": "Jaipur Handcrafted Ceramic Dinner Plate",
    "sku": "STOCK-TEST-1234AB",
    "vendor_id": 7,
    "movement_type": "RESTOCK",
    "movement_type_display": "Restock / Purchase",
    "quantity_changed": 20,
    "previous_stock": 30,
    "new_stock": 50,
    "reason": "Received batch invoice #REC-8841 from supplier",
    "reference_id": "PO-8841",
    "created_at": "2026-10-17T07:11:16.920456+00:00"
  }
}
```

---

API for Stock Movement Audit Logs  
url: http://192.168.1.52:8000/api/vendor/stock/logs/6/  
method: GET  

headers:  
Authorization: Bearer <vendor_token> (optional)  

params:  
movement_type: RESTOCK (optional, filter by RESTOCK, SALE, RETURN, DAMAGE, CORRECTION)  
limit: 50 (optional, default: 50)  

response:  
```json
{
  "success": true,
  "count": 2,
  "logs": [
    {
      "id": 2,
      "product_id": 6,
      "product_name": "Jaipur Handcrafted Ceramic Dinner Plate",
      "sku": "STOCK-TEST-1234AB",
      "vendor_id": 7,
      "movement_type": "DAMAGE",
      "movement_type_display": "Damaged / Expired / Lost",
      "quantity_changed": -5,
      "previous_stock": 50,
      "new_stock": 45,
      "reason": "Broken during warehouse transit",
      "reference_id": "DMG-102",
      "created_at": "2026-10-17T07:11:16.950123+00:00"
    },
    {
      "id": 1,
      "product_id": 6,
      "product_name": "Jaipur Handcrafted Ceramic Dinner Plate",
      "sku": "STOCK-TEST-1234AB",
      "vendor_id": 7,
      "movement_type": "RESTOCK",
      "movement_type_display": "Restock / Purchase",
      "quantity_changed": 20,
      "previous_stock": 30,
      "new_stock": 50,
      "reason": "Received batch invoice #REC-8841 from supplier",
      "reference_id": "PO-8841",
      "created_at": "2026-10-17T07:11:16.920456+00:00"
    }
  ]
}
```

API for List Product Variants
url: http://192.168.1.52:8000/api/vendor/products/1/variants/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "product_id": 1,
  "product_name": "Muga Silk Mekhela",
  "total_variants": 1,
  "variants": [
    {
      "id": 1,
      "product_id": 1,
      "title": "Golden / Free Size",
      "color": "Golden",
      "size": "Free Size",
      "material": "Muga Silk",
      "sku": "PROD-238508-Free Size-GOL-374",
      "price": 4500.0,
      "discount_price": 3999.0,
      "effective_price": 3999.0,
      "customer_price": 4725.0,
      "customer_discount_price": 4198.95,
      "customer_effective_price": 4198.95,
      "commission_rate_percent": 5.0,
      "stock_quantity": 10,
      "in_stock": true,
      "images": [
        {
          "id": 1,
          "image_url": "http://192.168.1.52:8000/media/products/variants/gallery/stole.jpg"
        }
      ],
      "is_active": true
    }
  ]
}

API for Create Product Variant
url: http://192.168.1.52:8000/api/vendor/products/1/variants/create/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
title: Golden / Free Size
color: Golden
size: Free Size
material: Muga Silk
price: 4500.00
discount_price: 3999.00
stock_quantity: 10
is_active: true
images: [optional files]
sizes: [{"size":"S","stock_quantity":15,"price":"999.00","discount_price":"799.00"}] (optional)

response:
{
  "success": true,
  "message": "Product variant created successfully",
  "variant": {
    "id": 1,
    "product_id": 1,
    "title": "Golden / Free Size",
    "color": "Golden",
    "size": "Free Size",
    "material": "Muga Silk",
    "sku": "PROD-238508-Free Size-GOL-374",
    "price": 4500.0,
    "discount_price": 3999.0,
    "effective_price": 3999.0,
    "customer_price": 4725.0,
    "customer_discount_price": 4198.95,
    "customer_effective_price": 4198.95,
    "commission_rate_percent": 5.0,
    "stock_quantity": 10,
    "in_stock": true,
    "images": [],
    "is_active": true
  },
  "product_stock_quantity": 10
}

API for Get Product Variant Detail
url: http://192.168.1.52:8000/api/vendor/variants/1/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "variant": {
    "id": 1,
    "product_id": 1,
    "title": "Golden / Free Size",
    "color": "Golden",
    "size": "Free Size",
    "material": "Muga Silk",
    "sku": "PROD-238508-Free Size-GOL-374",
    "price": 4500.0,
    "discount_price": 3999.0,
    "effective_price": 3999.0,
    "customer_price": 4725.0,
    "customer_discount_price": 4198.95,
    "customer_effective_price": 4198.95,
    "commission_rate_percent": 5.0,
    "stock_quantity": 10,
    "in_stock": true,
    "images": [],
    "is_active": true
  }
}

API for Update Product Variant
url: http://192.168.1.52:8000/api/vendor/variants/1/update/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
price: 4600.00
stock_quantity: 15

response:
{
  "success": true,
  "message": "Product variant updated successfully",
  "variant": {
    "id": 1,
    "product_id": 1,
    "title": "Golden / Free Size",
    "color": "Golden",
    "size": "Free Size",
    "material": "Muga Silk",
    "sku": "PROD-238508-Free Size-GOL-374",
    "price": 4600.0,
    "discount_price": 3999.0,
    "effective_price": 3999.0,
    "customer_price": 4830.0,
    "customer_discount_price": 4198.95,
    "customer_effective_price": 4198.95,
    "commission_rate_percent": 5.0,
    "stock_quantity": 15,
    "in_stock": true,
    "images": [],
    "is_active": true
  },
  "created_extras_count": 0,
  "product_stock_quantity": 15
}

API for Delete Product Variant
url: http://192.168.1.52:8000/api/vendor/variants/1/delete/
method: DELETE

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "message": "Product variant deleted successfully",
  "deleted_variant_id": 1,
  "deleted_variant_title": "Golden / Free Size",
  "product_stock_quantity": 0
}

API for Delete Product Variant Image
url: http://192.168.1.52:8000/api/vendor/variants/images/5/delete/
method: DELETE

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "message": "Variant image deleted successfully."
}

API for Vendor Orders List
url: http://192.168.1.52:8000/api/vendor/orders/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
status: ALL 
search: ORD-20261201 
date_from: 2026-12-01 
date_to: 2026-12-31
ordering: -created_at 
limit: 50 

response:
{
  "success": true,
  "count": 1,
  "orders": [
    {
      "id": 1,
      "order_number": "ORD-20261201-3742",
      "customer_name": "Riya Bora",
      "customer_phone": "9777700001",
      "customer_email": "riya@example.com",
      "shipping_address": "GS Road",
      "shipping_city": "Guwahati",
      "shipping_state": "Assam",
      "shipping_pincode": "781005",
      "total_amount": 4600.0,
      "vendor_subtotal": 4600.0,
      "payment_method": "COD",
      "payment_status": "PENDING",
      "payment": null,
      "status": "PENDING",
      "status_display": "Pending",
      "cancellation_requested": false,
      "return_requested": false,
      "can_cancel": true,
      "can_return": false,
      "active_request": null,
      "request_status_message": null,
      "item_count": 1,
      "items": [
        {
          "id": 1,
          "order_id": 1,
          "order_number": "ORD-20261201-3742",
          "vendor_id": 1,
          "vendor_name": "Assam Silk House",
          "product_id": 1,
          "product_name": "Muga Silk Mekhela",
          "product_sku": "PROD-238508-Free Size-GOL-374",
          "variant_id": 1,
          "variant_title": "Golden / Free Size",
          "price": 4600.0,
          "vendor_unit_price": 4140.0,
          "commission_rate": 10.0,
          "commission_amount": 460.0,
          "quantity": 1,
          "total_price": 4600.0,
          "status": "PENDING",
          "status_display": "Pending",
          "cancellation_requested": false,
          "return_requested": false,
          "can_cancel": true,
          "can_return": false,
          "active_request": null,
          "request_status_message": null,
          "courier_name": "",
          "tracking_number": "",
          "dispatch_date": null,
          "delivery_date": null,
          "created_at": "2026-12-01T08:14:39.984959+00:00"
        }
      ],
      "created_at": "2026-12-01T08:14:39.983518+00:00",
      "updated_at": "2026-12-01T08:14:39.983535+00:00"
    }
  ]
}

API for Vendor Order Detail
url: http://192.168.1.52:8000/api/vendor/orders/1/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "order": {
    "id": 1,
    "order_number": "ORD-20261201-3742",
    "customer_name": "Riya Bora",
    "customer_phone": "9777700001",
    "customer_email": "riya@example.com",
    "shipping_address": {
      "address": "GS Road",
      "city": "Guwahati",
      "state": "Assam",
      "pincode": "781005"
    },
    "shipping_city": "Guwahati",
    "shipping_state": "Assam",
    "shipping_pincode": "781005",
    "total_amount": 4600.0,
    "vendor_subtotal": 4600.0,
    "payment_method": "COD",
    "payment_status": "PENDING",
    "payment": {
      "method": "COD",
      "status": "PENDING"
    },
    "status": "PENDING",
    "status_display": "Pending",
    "cancellation_requested": false,
    "return_requested": false,
    "can_cancel": true,
    "can_return": false,
    "active_request": null,
    "request_status_message": null,
    "item_count": 1,
    "items": [
      {
        "id": 1,
        "order_id": 1,
        "order_number": "ORD-20261201-3742",
        "vendor_id": 1,
        "vendor_name": "Assam Silk House",
        "product_id": 1,
        "product_name": "Muga Silk Mekhela",
        "product_sku": "PROD-238508-Free Size-GOL-374",
        "variant_id": 1,
        "variant_title": "Golden / Free Size",
        "price": 4600.0,
        "vendor_unit_price": 4140.0,
        "commission_rate": 10.0,
        "commission_amount": 460.0,
        "quantity": 1,
        "total_price": 4600.0,
        "status": "PENDING",
        "status_display": "Pending",
        "courier_name": "",
        "tracking_number": "",
        "dispatch_date": null,
        "delivery_date": null,
        "created_at": "2026-12-01T08:14:39.984959+00:00"
      }
    ],
    "created_at": "2026-12-01T08:14:39.983518+00:00",
    "updated_at": "2026-12-01T08:14:39.983535+00:00",
    "customer": {
      "name": "Riya Bora",
      "phone": "9777700001",
      "email": "riya@example.com"
    },
    "status_history": []
  }
}

API for Vendor Order Status Update
url: http://192.168.1.52:8000/api/vendor/orders/1/status/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
status: DELIVERED
courier_name: Delhivery
tracking_number: DLV123

response:
{
  "success": true,
  "message": "Order status successfully updated to 'DELIVERED'.",
  "order_id": 1,
  "order_number": "ORD-20261201-3742",
  "previous_status": "PENDING",
  "new_status": "DELIVERED",
  "tracking_info": {
    "courier_name": "Delhivery",
    "tracking_number": "DLV123",
    "dispatch_date": null
  }
}

API for Vendor Sales Overview
url: http://192.168.1.52:8000/api/vendor/sales/overview/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
period: month (optional)

response:
{
  "success": true,
  "period": "month",
  "kpis": {
    "total_revenue": 4600.0,
    "total_orders": 1,
    "units_sold": 1,
    "average_order_value": 4600.0,
    "delivered_orders": 1,
    "processing_orders": 0,
    "shipped_orders": 0,
    "cancelled_orders": 0,
    "currency": "INR"
  },
  "status_breakdown": {
    "PENDING": 0,
    "CONFIRMED": 0,
    "PROCESSING": 0,
    "SHIPPED": 0,
    "DELIVERED": 1,
    "CANCEL_REQUESTED": 0,
    "RETURN_REQUESTED": 0,
    "CANCELLED": 0,
    "RETURNED": 0
  },
  "daily_trend": [
    {
      "date": "2026-12-01",
      "orders": 1,
      "revenue": 4600.0
    }
  ],
  "top_selling_products": [
    {
      "product_id": 1,
      "name": "Muga Silk Mekhela",
      "sku": "PROD-238508-Free Size-GOL-374",
      "units_sold": 1,
      "revenue": 4600.0
    }
  ]
}

API for Vendor Earnings Overview
url: http://192.168.1.52:8000/api/vendor/earnings/overview/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "balance_summary": {
    "lifetime_gross_sales": 4600.0,
    "platform_commission_rate_percent": 5.0,
    "total_commission_deducted": 460.0,
    "lifetime_net_earnings": 4140.0,
    "available_balance": 4140.0,
    "pending_clearance": 0.0,
    "total_withdrawn": 0.0,
    "pending_payout_requests": 0.0,
    "currency": "INR"
  },
  "recent_earnings": [all other types of dash
    {
      "id": 1,
      "vendor_id": 1,
      "order_id": 1,
      "order_number": "ORD-20261201-3742",
      "order_item_id": 1,
      "gross_amount": 4600.0,
      "commission_rate": 10.0,
      "commission_amount": 460.0,
      "net_amount": 4140.0,
      "status": "AVAILABLE",
      "status_display": "Available for Withdrawal",
      "cleared_at": "2026-12-01T08:14:40.021367+00:00",
      "created_at": "2026-12-01T08:14:40.025820+00:00"
    }
  ]
}

API for Vendor Payout Request
url: http://192.168.1.52:8000/api/vendor/payout/request/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
amount: 1000
notes: Weekly settlement

response:
{
  "success": true,
  "message": "Withdrawal request of ₹1000.00 submitted successfully! Funds will be credited after compliance processing.",
  "payout": {
    "id": 1,
    "payout_number": "PAY-20261201-8162",
    "vendor_id": 1,
    "vendor_name": "Assam Silk House",
    "amount": 1000.0,
    "bank_name": "HDFC Bank",
    "account_number": "50100492817291",
    "ifsc_code": "HDFC0000123",
    "status": "PENDING",
    "status_display": "Pending Approval",
    "utr_number": "",
    "admin_notes": "Weekly settlement",
    "requested_at": "2026-12-01T08:14:40.066187+00:00",
    "processed_at": null
  },
  "remaining_available_balance": 3140.0
}

API for Vendor Payout History
url: http://192.168.1.52:8000/api/vendor/payout/history/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
status: ALL (optional)
limit: 50 (optional)

response:
{
  "success": true,
  "count": 1,
  "payouts": [
    {
      "id": 1,
      "payout_number": "PAY-20261201-8162",
      "vendor_id": 1,
      "vendor_name": "Assam Silk House",
      "amount": 1000.0,
      "bank_name": "HDFC Bank",
      "account_number": "50100492817291",
      "ifsc_code": "HDFC0000123",
      "status": "PENDING",
      "status_display": "Pending Approval",
      "utr_number": "",
      "admin_notes": "Weekly settlement",
      "requested_at": "2026-12-01T08:14:40.066187+00:00",
      "processed_at": null
    }
  ]
}

API for Vendor Payout Detail
url: http://192.168.1.52:8000/api/vendor/payout/detail/1/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
none

response:
{
  "success": true,
  "payout": {
    "id": 1,
    "payout_number": "PAY-20261201-8162",
    "vendor_id": 1,
    "vendor_name": "Assam Silk House",
    "amount": 1000.0,
    "bank_name": "HDFC Bank",
    "account_number": "50100492817291",
    "ifsc_code": "HDFC0000123",
    "status": "PENDING",
    "status_display": "Pending Approval",
    "utr_number": "",
    "admin_notes": "Weekly settlement",
    "requested_at": "2026-12-01T08:14:40.066187+00:00",
    "processed_at": null
  }
}

API for Shadowfax Serviceability Check
url: http://192.168.1.52:8000/api/shipping/shadowfax/serviceability/?pincode=781001&service=customer_delivery
method: GET

headers:
none

params:
pincode: 781001
service: customer_delivery (optional)

API for Create Shadowfax Shipment
url: http://192.168.1.52:8000/api/vendor/orders/1/shadowfax/create/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
shipment_type: FORWARD (optional: FORWARD or REVERSE)
reason: Ready for pickup (optional)

API for Track Shadowfax Shipment
url: http://192.168.1.52:8000/api/vendor/orders/1/shadowfax/track/
method: GET

headers:
Authorization: Bearer <vendor_token>

params:
none

API for Cancel Shadowfax Shipment
url: http://192.168.1.52:8000/api/vendor/orders/1/shadowfax/cancel/
method: POST

headers:
Authorization: Bearer <vendor_token>

params:
cancel_remarks: Cancelled by seller (optional)

API for Shadowfax Webhook Callback
url: http://192.168.1.52:8000/api/shipping/shadowfax/webhook/
method: POST

headers:
Content-Type: application/json
X-Shadowfax-Secret: <optional webhook secret>

params:
awb_number: SFX123456
status: DELIVERED





