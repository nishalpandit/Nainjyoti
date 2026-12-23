import json
import secrets
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

from .models import OrderStatusHistory, ShadowfaxShipment


class ShadowfaxError(Exception):
    """Raised when Shadowfax API returns an error or invalid response."""

    def __init__(self, message, status_code=400, raw_response=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.raw_response = raw_response or {}


def _get_config():
    token = getattr(settings, 'SHADOWFAX_API_TOKEN', '') or ''
    base_url = (getattr(settings, 'SHADOWFAX_BASE_URL', 'https://dale.staging.shadowfax.in/api') or '').rstrip('/')
    return token.strip(), base_url


def _sfx_request(method, path, payload=None, query=None):
    token, base_url = _get_config()
    url = f"{base_url}{path}"
    if query:
        url = f"{url}?{urllib.parse.urlencode(query)}"

    headers = {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        'Authorization': f'Token {token}',
    }
    body = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method.upper())

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_text = resp.read().decode('utf-8') or '{}'
            return resp.status, json.loads(raw_text)
    except urllib.error.HTTPError as exc:
        raw_text = exc.read().decode('utf-8', errors='replace')
        try:
            err_json = json.loads(raw_text)
        except Exception:
            err_json = {'raw': raw_text}
        msg = err_json.get('message') or err_json.get('responseMsg') or err_json.get('detail') or err_json.get('error') or f"Shadowfax HTTP {exc.code}"
        raise ShadowfaxError(msg, status_code=exc.code, raw_response=err_json)
    except urllib.error.URLError as exc:
        raise ShadowfaxError(f"Shadowfax connection error: {exc.reason}", status_code=502)
    except Exception as exc:
        raise ShadowfaxError(f"Shadowfax request failed: {exc}", status_code=502)


def _clean_phone(phone, fallback='9999999999'):
    digits = ''.join(ch for ch in str(phone or '') if ch.isdigit())
    return digits[-10:] if len(digits) >= 10 else fallback


def _clean_pincode(pincode, fallback='781001'):
    digits = ''.join(ch for ch in str(pincode or '') if ch.isdigit())
    return int(digits[:6]) if len(digits) >= 6 else int(fallback)


def check_serviceability(pincode, service='customer_delivery'):
    pin_str = ''.join(ch for ch in str(pincode or '') if ch.isdigit())
    if len(pin_str) != 6:
        raise ShadowfaxError("Please provide a valid 6-digit pincode.", status_code=400)

    token, _ = _get_config()
    if not token:
        return {
            'success': True,
            'serviceable': True,
            'pincode': pin_str,
            'service': service,
            'is_sandbox': True,
            'message': 'Serviceability checked in sandbox mode (no SHADOWFAX_API_TOKEN configured).',
        }

    _, data = _sfx_request(
        'GET',
        '/v1/clients/serviceability/',
        query={'service': service, 'pincodes': pin_str},
    )
    if isinstance(data, list):
        serviceable = any(str(entry.get('code', '')) == pin_str for entry in data if isinstance(entry, dict)) or len(data) > 0
    elif isinstance(data, dict):
        serviceable = bool(
            data.get('serviceable')
            or (isinstance(data.get('data'), list) and len(data.get('data')) > 0)
            or (isinstance(data.get('pincodes'), list) and pin_str in [str(p) for p in data.get('pincodes')])
        )
    else:
        serviceable = False
    return {
        'success': True,
        'serviceable': serviceable,
        'pincode': pin_str,
        'service': service,
        'is_sandbox': False,
        'raw': data,
    }


def build_order_payload(order, vendor, vendor_items, client_order_id, shipment_type='FORWARD'):
    items_list = list(vendor_items)
    subtotal = sum((Decimal(str(it.total_price)) for it in items_list), Decimal('0.00'))
    is_cod = (order.payment_method == 'COD' and order.payment_status != 'PAID' and shipment_type == 'FORWARD')

    customer_block = {
        'name': order.customer_name or 'Customer',
        'contact': _clean_phone(order.customer_phone),
        'address_line_1': order.shipping_address or 'Address',
        'city': order.shipping_city or 'Guwahati',
        'state': order.shipping_state or 'Assam',
        'pincode': _clean_pincode(order.shipping_pincode),
    }
    vendor_block = {
        'name': vendor.business_name or vendor.owner_name or 'Assam Crafts Seller',
        'contact': _clean_phone(vendor.phone),
        'address_line_1': vendor.address or 'Seller Warehouse',
        'city': vendor.city or 'Guwahati',
        'state': vendor.state or 'Assam',
        'pincode': _clean_pincode(vendor.pincode),
        'pickup_type': 'warehouse',
    }

    product_details = [
        {
            'sku_id': str(it.product_sku or it.product_id or it.id),
            'sku_name': f"{it.product_name}" + (f" ({it.variant_title})" if it.variant_title else ''),
            'quantity': int(it.quantity),
            'sku_quantity': int(it.quantity),
            'price': float(it.price),
            'sku_price': float(it.price),
        }
        for it in items_list
    ]

    return {
        'order_details': {
            'client_order_id': client_order_id,
            'customer_order_id': order.order_number,
            'actual_weight': max(100, sum(int(it.quantity) * 250 for it in items_list)),
            'volumetric_weight': max(100, sum(int(it.quantity) * 250 for it in items_list)),
            'product_value': float(subtotal),
            'payment_mode': 'COD' if is_cod else 'Prepaid',
            'cod_amount': str(float(subtotal)) if is_cod else '0',
            'total_amount': float(subtotal),
            'order_service': 'reverse' if shipment_type == 'REVERSE' else 'regular',
        },
        'customer_details': vendor_block if shipment_type == 'REVERSE' else customer_block,
        'pickup_details': customer_block if shipment_type == 'REVERSE' else vendor_block,
        'return_details': {
            'name': vendor_block['name'],
            'contact': vendor_block['contact'],
            'address_line_1': vendor_block['address_line_1'],
            'city': vendor_block['city'],
            'state': vendor_block['state'],
            'pincode': vendor_block['pincode'],
            'return_type': 'origin',
        },
        'product_details': product_details,
    }


def create_shipment(order, vendor, vendor_items, shipment_type='FORWARD', reason=''):
    shipment_type = 'REVERSE' if str(shipment_type).upper() == 'REVERSE' else 'FORWARD'
    existing = ShadowfaxShipment.objects.filter(
        order=order,
        vendor=vendor,
        shipment_type=shipment_type,
    ).exclude(status__in=['CANCELLED', 'FAILED']).first()
    if existing:
        return existing, False

    prefix = 'SFX-REV' if shipment_type == 'REVERSE' else 'SFX'
    base_client_id = f"{prefix}-{order.order_number}-V{vendor.id}"
    if ShadowfaxShipment.objects.filter(client_order_id=base_client_id).exists():
        base_client_id = f"{base_client_id}-{secrets.token_hex(2).upper()}"

    payload = build_order_payload(order, vendor, vendor_items, base_client_id, shipment_type=shipment_type)
    token, _ = _get_config()

    if not token:
        awb = f"SFXTEST{timezone.now().strftime('%m%d')}{secrets.token_hex(3).upper()}"
        raw_resp = {
            'message': 'Success',
            'sandbox': True,
            'data': {'awb_number': awb, 'client_order_id': base_client_id},
        }
        is_sandbox = True
    else:
        _, raw_resp = _sfx_request('POST', '/v3/clients/orders/', payload=payload)
        msg = str(raw_resp.get('message', '')).strip()
        if msg and msg.lower() != 'success':
            ShadowfaxShipment.objects.create(
                order=order,
                vendor=vendor,
                shipment_type=shipment_type,
                client_order_id=base_client_id,
                status='FAILED',
                is_sandbox=False,
                raw_request=payload,
                raw_response=raw_resp,
            )
            raise ShadowfaxError(
                raw_resp.get('errors') or raw_resp.get('detail') or f"Shadowfax rejected order: {msg}",
                status_code=400,
                raw_response=raw_resp,
            )
        data_block = raw_resp.get('data') if isinstance(raw_resp.get('data'), dict) else raw_resp
        awb = str(
            data_block.get('awb_number')
            or data_block.get('sfx_order_id')
            or data_block.get('waybill')
            or ''
        ).strip()
        if not awb:
            raise ShadowfaxError("Shadowfax did not return an AWB number.", status_code=502, raw_response=raw_resp)
        is_sandbox = False

    tracking_url = f"https://tracker.shadowfax.in/#/track/{awb}" if awb else ''
    shipment = ShadowfaxShipment.objects.create(
        order=order,
        vendor=vendor,
        shipment_type=shipment_type,
        client_order_id=base_client_id,
        awb_number=awb,
        status='CREATED',
        tracking_url=tracking_url,
        is_sandbox=is_sandbox,
        raw_request=payload,
        raw_response=raw_resp,
    )

    if shipment_type == 'FORWARD':
        for item in vendor_items:
            item.courier_name = 'Shadowfax'
            item.tracking_number = awb
            item.save(update_fields=['courier_name', 'tracking_number', 'updated_at'])

    OrderStatusHistory.objects.create(
        order=order,
        vendor=vendor,
        old_status=order.status,
        new_status=order.status,
        notes=reason or f"Shadowfax {shipment_type.lower()} shipment created (AWB: {awb}).",
    )
    return shipment, True


def track_shipment(shipment):
    token, _ = _get_config()
    if not token or shipment.is_sandbox or not shipment.awb_number:
        return {
            'shipment': shipment.to_dict(),
            'live': False,
            'events': [],
        }

    _, raw_resp = _sfx_request('GET', f'/v3/clients/orders/{shipment.awb_number}/track/')
    data_block = (
        raw_resp.get('order_details')
        if isinstance(raw_resp.get('order_details'), dict)
        else (raw_resp.get('data') if isinstance(raw_resp.get('data'), dict) else raw_resp)
    )
    remote_status = data_block.get('status') or data_block.get('current_status') or ''
    if remote_status:
        mapped_ship_status, _ = map_shadowfax_status(remote_status)
        if mapped_ship_status and mapped_ship_status != shipment.status:
            shipment.status = mapped_ship_status
            shipment.save(update_fields=['status', 'updated_at'])

    return {
        'shipment': shipment.to_dict(),
        'live': True,
        'events': raw_resp.get('tracking_details', []) if isinstance(raw_resp, dict) else [],
        'raw': raw_resp,
    }


def cancel_shipment(shipment, cancel_remarks='Cancelled by seller'):
    if shipment.status in ('CANCELLED', 'DELIVERED'):
        raise ShadowfaxError(f"Shipment is already {shipment.status} and cannot be cancelled.", status_code=400)

    token, _ = _get_config()
    raw_resp = {'message': 'Success', 'sandbox': True}
    if token and not shipment.is_sandbox:
        _, raw_resp = _sfx_request(
            'POST',
            '/v3/clients/orders/cancel/',
            payload={
                'request_id': shipment.awb_number or shipment.client_order_id,
                'cancel_remarks': cancel_remarks,
            },
        )
        msg = str(raw_resp.get('message', '')).strip()
        if msg and msg.lower() != 'success':
            raise ShadowfaxError(f"Shadowfax cancellation failed: {msg}", status_code=400, raw_response=raw_resp)

    shipment.status = 'CANCELLED'
    shipment.raw_response = raw_resp
    shipment.save(update_fields=['status', 'raw_response', 'updated_at'])

    OrderStatusHistory.objects.create(
        order=shipment.order,
        vendor=shipment.vendor,
        old_status=shipment.order.status,
        new_status=shipment.order.status,
        notes=f"Shadowfax shipment {shipment.awb_number or shipment.client_order_id} cancelled: {cancel_remarks}",
    )
    return shipment


def map_shadowfax_status(raw_status):
    """Map Shadowfax webhook/tracking status string -> (ShadowfaxShipment.status, Order.status or None)."""
    norm = str(raw_status or '').strip().upper().replace(' ', '_').replace('-', '_')
    mapping = {
        'NEW': ('CREATED', None),
        'CREATED': ('CREATED', None),
        'ORDER_CREATED': ('CREATED', None),
        'ASSIGNED': ('PICKUP_SCHEDULED', 'PROCESSING'),
        'ACCEPTED': ('PICKUP_SCHEDULED', 'PROCESSING'),
        'PICKUP_SCHEDULED': ('PICKUP_SCHEDULED', 'PROCESSING'),
        'OUT_FOR_PICKUP': ('PICKUP_SCHEDULED', 'PROCESSING'),
        'PICKED_UP': ('PICKED_UP', 'SHIPPED'),
        'IN_TRANSIT': ('IN_TRANSIT', 'SHIPPED'),
        'RECEIVED_AT_HUB': ('IN_TRANSIT', 'SHIPPED'),
        'OUT_FOR_DELIVERY': ('OUT_FOR_DELIVERY', 'SHIPPED'),
        'OFD': ('OUT_FOR_DELIVERY', 'SHIPPED'),
        'DELIVERED': ('DELIVERED', 'DELIVERED'),
        'RTO': ('RTO', 'RETURNED'),
        'RTO_INITIATED': ('RTO', 'RETURNED'),
        'RTO_DELIVERED': ('RTO', 'RETURNED'),
        'RETURNED': ('RTO', 'RETURNED'),
        'CANCELLED': ('CANCELLED', 'CANCELLED'),
        'CANCELED': ('CANCELLED', 'CANCELLED'),
    }
    return mapping.get(norm, (None, None))
