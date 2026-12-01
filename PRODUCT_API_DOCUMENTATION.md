API for Create Product  
url: http://192.168.1.52:8000/api/vendor/product/create/  
method: POST  

headers:  
Authorization: Bearer <vendor_token> (required - strictly mandatory to bind product to seller store)  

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
    "is_approved": true,
    "created_at": "2026-10-17T05:12:37.568900+00:00",
    "updated_at": "2026-10-17T05:12:37.568922+00:00"
  }
}
```

unauthorized_error_response (401):  
```json
{
  "success": false,
  "message": "Authentication required. Please provide a valid Vendor Bearer token in the 'Authorization' header."
}
```

---

API for List Products  
url: http://192.168.1.52:8000/api/vendor/product/list/  
method: GET  

headers:  
Authorization: Bearer <vendor_token> (required - strictly mandatory to scope product catalog to authenticated vendor)  

params:  
category_id: 2 (optional, filter by Category master ID)  
category: Electronics (optional, filter by Category master name)  
search: Watch (optional, search in product name, SKU, or description)  
status: ACTIVE (optional, filter by ACTIVE, INACTIVE, OUT_OF_STOCK)  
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

unauthorized_error_response (401):  
```json
{
  "success": false,
  "message": "Authentication required. Please provide a valid Vendor Bearer token in the 'Authorization' header."
}
```

---

API for Get Product Details  
url: http://192.168.1.52:8000/api/vendor/product/detail/1/  
method: GET  

headers:  
Authorization: Bearer <vendor_token> (required - strictly mandatory to verify store ownership)  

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

unauthorized_error_response (401):  
```json
{
  "success": false,
  "message": "Authentication required. Please provide a valid Vendor Bearer token in the 'Authorization' header."
}
```

forbidden_error_response (403):  
```json
{
  "success": false,
  "message": "Access denied. You do not have permission to view this product."
}
```

---

API for Update Product  
url: http://192.168.1.52:8000/api/vendor/product/update/1/  
method: POST  

headers:  
Authorization: Bearer <vendor_token> (required - strictly mandatory to verify store ownership)  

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

unauthorized_error_response (401):  
```json
{
  "success": false,
  "message": "Authentication required. Please provide a valid Vendor Bearer token in the 'Authorization' header."
}
```

forbidden_error_response (403):  
```json
{
  "success": false,
  "message": "Access denied. You do not have permission to modify this product."
}
```

---

API for Delete Product  
url: http://192.168.1.52:8000/api/vendor/product/delete/1/  
method: POST  

headers:  
Authorization: Bearer <vendor_token> (required - strictly mandatory to verify store ownership)  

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

unauthorized_error_response (401):  
```json
{
  "success": false,
  "message": "Authentication required. Please provide a valid Vendor Bearer token in the 'Authorization' header."
}
```

forbidden_error_response (403):  
```json
{
  "success": false,
  "message": "Access denied. You do not have permission to delete this product."
}
```

---

API for Home Promotional Carousel Banners  
url: http://192.168.1.52:8000/api/user/banners/  
alias_url: http://192.168.1.52:8000/api/banners/  
method: GET  

headers:  
none (Public endpoint for guest and mobile app users)  

params:  
none  

response:  
```json
{
  "success": true,
  "message": "Banners fetched successfully",
  "count": 1,
  "banners": [
    {
      "id": 1,
      "title": "Super Vendor Super Weekend",
      "subtitle": "Direct from 85+ verified flagship merchants. Exclusive drops & warranty.",
      "badge_text": "⚡ FLASH SALE 50% OFF",
      "image": "http://192.168.1.52:8000/media/banners/super_vendor_weekend.png",
      "image_url": "http://192.168.1.52:8000/media/banners/super_vendor_weekend.png",
      "category_id": 43,
      "category_name": "Japi and Mask Craft",
      "button_text": "Shop Deals",
      "link_url": "",
      "display_order": 1,
      "status": "ACTIVE",
      "created_at": "2026-10-26T06:48:46.455904+00:00",
      "updated_at": "2026-10-26T06:48:46.455930+00:00"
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
      "image_url": null,
      "images": [],
      "is_active": true
    }
  ],
  "color_groups": [
    {
      "color": "Golden",
      "images": [],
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
          "image_url": null,
          "images": [],
          "is_active": true
        }
      ],
      "total_stock": 10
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
    "image_url": null,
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
    "image_url": null,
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
    "image_url": null,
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
status: ALL (optional)
search: ORD-20261201 (optional)
date_from: 2026-12-01 (optional)
date_to: 2026-12-31 (optional)
ordering: -created_at (optional)
limit: 50 (optional)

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
  "recent_earnings": [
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
