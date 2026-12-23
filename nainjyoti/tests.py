import hashlib
import hmac
import json
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (
    CartItem,
    Category,
    CommissionRateHistory,
    CommissionSetting,
    Notification,
    Order,
    OrderItem,
    OrderRequest,
    PaymentTransaction,
    Product,
    ProductReview,
    ProductVariant,
    StockLog,
    UserAddress,
    UserProfile,
    VendorProfile,
    VendorEarning,
    VendorPayout,
)


class CustomerCommerceAPITests(TestCase):
    def setUp(self):
        customer_user = User.objects.create_user(username='commerce_customer')
        self.customer = UserProfile.objects.create(
            user=customer_user,
            first_name='Ananya',
            last_name='Iyer',
            phone='9666600001',
            email='commerce@example.com',
        )
        other_user = User.objects.create_user(username='other_commerce_customer')
        self.other_customer = UserProfile.objects.create(
            user=other_user,
            first_name='Other',
            last_name='Customer',
            phone='9666600002',
        )
        self.auth = {'HTTP_AUTHORIZATION': f'Bearer {self.customer.auth_token}'}
        self.other_auth = {'HTTP_AUTHORIZATION': f'Bearer {self.other_customer.auth_token}'}
        self.address = UserAddress.objects.create(
            user=self.customer,
            full_name='Ananya Iyer',
            phone='9666600001',
            address_line_1='12 MG Road',
            city='Bengaluru',
            state='Karnataka',
            pincode='560001',
            country='India',
            is_default=True,
        )
        vendor_user = User.objects.create_user(username='commerce_vendor')
        self.vendor = VendorProfile.objects.create(
            user=vendor_user,
            business_name='Commerce Store',
            owner_name='Vendor Owner',
            phone='9666600003',
            status='APPROVED',
        )
        self.category = Category.objects.create(name='Commerce Category', status='ACTIVE')
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name='Simple Checkout Product',
            sku='CHECKOUT-SIMPLE-1',
            price='1000.00',
            discount_price='800.00',
            stock_quantity=10,
            status='ACTIVE',
            is_approved=True,
        )
        self.variant_product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name='Variant Checkout Product',
            sku='CHECKOUT-VARIANT-1',
            price='2000.00',
            stock_quantity=1,
            status='ACTIVE',
            is_approved=True,
        )
        self.variant = ProductVariant.objects.create(
            product=self.variant_product,
            title='Black / Large',
            color='Black',
            size='L',
            sku='CHECKOUT-VARIANT-BLK-L',
            price='1800.00',
            discount_price='1500.00',
            stock_quantity=5,
            is_active=True,
        )

    def post_json(self, url, payload, headers=None):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type='application/json',
            **(self.auth if headers is None else headers),
        )

    def add_cart_rows(self):
        CartItem.objects.create(user=self.customer, product=self.product, quantity=2)
        CartItem.objects.create(
            user=self.customer,
            product=self.variant_product,
            variant=self.variant,
            quantity=1,
        )

    def checkout(self, payment_method='COD'):
        return self.post_json(
            reverse('api_user_checkout'),
            {'address_id': self.address.id, 'payment_method': payment_method},
        )

    def test_category_and_product_catalogue_are_public_and_random_feed_is_safe(self):
        hidden_product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name='Unapproved Hidden Product',
            sku='HIDDEN-UNAPPROVED-1',
            price='500.00',
            stock_quantity=5,
            status='ACTIVE',
            is_approved=False,
        )

        category_response = self.client.get(reverse('api_user_category_list'))
        search_response = self.client.get(reverse('api_user_product_search'))
        detail_response = self.client.get(reverse('api_user_product_detail', args=[self.product.id]))
        variants_response = self.client.get(reverse('api_user_product_variants', args=[self.variant_product.id]))
        random_response = self.client.get(reverse('api_user_random_products'), {'limit': 100})
        random_alias_response = self.client.get(reverse('api_random_products_alias'), {'limit': 1})

        for response in (
            category_response,
            search_response,
            detail_response,
            variants_response,
            random_response,
            random_alias_response,
        ):
            self.assertEqual(response.status_code, 200, response.content)

        random_body = random_response.json()
        returned_ids = {item['id'] for item in random_body['products']}
        self.assertTrue(random_body['randomized'])
        self.assertIn(self.product.id, returned_ids)
        self.assertIn(self.variant_product.id, returned_ids)
        self.assertNotIn(hidden_product.id, returned_ids)
        self.assertEqual(random_body['returned_count'], 2)
        self.assertIn('no-store', random_response['Cache-Control'])
        self.assertEqual(
            self.client.get(reverse('api_user_random_products'), {'limit': 101}).status_code,
            400,
        )

    def test_cod_checkout_creates_order_deducts_stock_and_clears_cart(self):
        self.add_cart_rows()
        response = self.checkout('COD')

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(body['order']['total_amount'], 3255.0)
        self.assertEqual(body['order']['payment_method'], 'COD')
        self.assertFalse(body['payment']['requires_online_payment'])
        self.assertTrue(body['cart_cleared'])
        self.assertFalse(CartItem.objects.filter(user=self.customer).exists())
        self.product.refresh_from_db()
        self.variant.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)
        self.assertEqual(self.variant.stock_quantity, 4)
        self.assertEqual(StockLog.objects.filter(movement_type='SALE').count(), 2)
        self.assertEqual(Notification.objects.filter(user=self.customer).count(), 1)
        order_items = list(OrderItem.objects.filter(order_id=body['order']['id']).order_by('id'))
        self.assertEqual(float(order_items[0].vendor_unit_price), 800.0)
        self.assertEqual(float(order_items[0].price), 840.0)
        self.assertEqual(float(order_items[0].commission_amount), 80.0)
        self.assertEqual(float(order_items[1].vendor_unit_price), 1500.0)
        self.assertEqual(float(order_items[1].price), 1575.0)
        self.assertEqual(float(order_items[1].commission_amount), 75.0)

    def test_checkout_validation_rolls_back_everything(self):
        CartItem.objects.create(user=self.customer, product=self.product, quantity=11)
        response = self.checkout('COD')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(PaymentTransaction.objects.count(), 0)
        self.assertEqual(CartItem.objects.filter(user=self.customer).count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 10)

    def test_delivered_order_records_markup_as_platform_commission(self):
        CartItem.objects.create(user=self.customer, product=self.product, quantity=1)
        checkout = self.checkout('COD')
        self.assertEqual(checkout.status_code, 201, checkout.content)
        order_id = checkout.json()['order']['id']

        delivered = self.client.post(
            reverse('api_vendor_order_status_update', args=[order_id]),
            data=json.dumps({'status': 'DELIVERED'}),
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {self.vendor.auth_token}',
        )

        self.assertEqual(delivered.status_code, 200, delivered.content)
        earning = VendorEarning.objects.get(order_id=order_id)
        self.assertEqual(earning.gross_amount, Decimal('840.00'))
        self.assertEqual(earning.commission_rate, Decimal('5.00'))
        self.assertEqual(earning.commission_amount, Decimal('40.00'))
        self.assertEqual(earning.net_amount, Decimal('800.00'))

    @override_settings(PAYMENT_WEBHOOK_SECRET='test-payment-secret')
    def test_online_checkout_payment_status_and_signed_verification(self):
        CartItem.objects.create(user=self.customer, product=self.product, quantity=1)
        checkout = self.checkout('ONLINE')
        self.assertEqual(checkout.status_code, 201, checkout.content)
        payment = checkout.json()['payment']
        self.assertEqual(payment['status'], 'INITIATED')
        self.assertTrue(payment['requires_online_payment'])

        status_response = self.client.get(
            reverse('api_user_payment_status', args=[payment['reference']]),
            **self.auth,
        )
        self.assertEqual(status_response.status_code, 200)

        provider = 'TEST_GATEWAY'
        provider_order_id = 'gateway_order_1'
        provider_payment_id = 'gateway_payment_1'
        signed_payload = '|'.join([
            payment['reference'], 'PAID', provider, provider_order_id, provider_payment_id,
        ])
        signature = hmac.new(
            b'test-payment-secret',
            signed_payload.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()
        verified = self.client.post(
            reverse('api_user_payment_verify'),
            data=json.dumps({
                'payment_reference': payment['reference'],
                'status': 'PAID',
                'provider': provider,
                'provider_order_id': provider_order_id,
                'provider_payment_id': provider_payment_id,
            }),
            content_type='application/json',
            HTTP_X_PAYMENT_SIGNATURE=signature,
            **self.auth,
        )
        self.assertEqual(verified.status_code, 200, verified.content)
        self.assertEqual(verified.json()['payment']['status'], 'PAID')

    def test_order_history_detail_and_tracking_are_customer_scoped(self):
        self.add_cart_rows()
        checkout = self.checkout('COD').json()
        order_id = checkout['order']['id']

        history = self.client.get(reverse('api_user_orders_list'), **self.auth)
        detail = self.client.get(reverse('api_user_order_detail', args=[order_id]), **self.auth)
        tracking = self.client.get(reverse('api_user_order_tracking', args=[order_id]), **self.auth)
        forbidden = self.client.get(reverse('api_user_order_detail', args=[order_id]), **self.other_auth)

        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()['count'], 1)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(tracking.status_code, 200)
        self.assertEqual(len(tracking.json()['items']), 2)
        self.assertEqual(forbidden.status_code, 404)

    def test_cancel_and_return_requests_validate_order_state(self):
        CartItem.objects.create(user=self.customer, product=self.product, quantity=1)
        order_id = self.checkout('COD').json()['order']['id']
        cancel = self.post_json(
            reverse('api_user_order_request_create', args=[order_id]),
            {'request_type': 'CANCEL', 'reason': 'Ordered by mistake'},
        )
        duplicate = self.post_json(
            reverse('api_user_order_request_create', args=[order_id]),
            {'request_type': 'CANCEL', 'reason': 'Still want to cancel'},
        )
        early_return = self.post_json(
            reverse('api_user_order_request_create', args=[order_id]),
            {'request_type': 'RETURN', 'reason': 'Not needed'},
        )

        self.assertEqual(cancel.status_code, 201, cancel.content)
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(early_return.status_code, 400)
        self.assertEqual(OrderRequest.objects.count(), 1)
        listing = self.client.get(reverse('api_user_order_request_list'), **self.auth)
        self.assertEqual(listing.json()['total_count'], 1)

        order = Order.objects.get(pk=order_id)
        order.status = 'DELIVERED'
        order.save(update_fields=['status', 'updated_at'])
        order_item = order.items.first()
        order_item.status = 'DELIVERED'
        order_item.save(update_fields=['status', 'updated_at'])
        returned = self.post_json(
            reverse('api_user_order_request_create', args=[order_id]),
            {
                'request_type': 'RETURN',
                'order_item_id': order_item.id,
                'reason': 'Item arrived damaged',
            },
        )
        self.assertEqual(returned.status_code, 201, returned.content)

    def test_review_create_list_update_delete(self):
        created = self.post_json(
            reverse('api_product_reviews', args=[self.product.id]),
            {'rating': 4, 'title': 'Good product', 'comment': 'Works as expected.'},
        )
        self.assertEqual(created.status_code, 201, created.content)
        review_id = created.json()['review']['id']
        self.assertFalse(created.json()['review']['is_verified_purchase'])

        listing = self.client.get(reverse('api_product_reviews', args=[self.product.id]))
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()['average_rating'], 4.0)
        updated = self.post_json(
            reverse('api_user_review_update', args=[review_id]),
            {'rating': 5, 'comment': 'Even better after more use.'},
        )
        self.assertEqual(updated.json()['review']['rating'], 5)
        forbidden = self.post_json(
            reverse('api_user_review_update', args=[review_id]),
            {'rating': 1},
            headers=self.other_auth,
        )
        self.assertEqual(forbidden.status_code, 404)
        deleted = self.client.delete(reverse('api_user_review_delete', args=[review_id]), **self.auth)
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(ProductReview.objects.exists())

    def test_notification_list_count_and_read_controls(self):
        notification = Notification.objects.create(
            user=self.customer,
            notification_type='SYSTEM',
            title='Welcome',
            message='Welcome to Nainjyoti.',
        )
        listing = self.client.get(reverse('api_user_notifications_list'), **self.auth)
        count = self.client.get(reverse('api_user_notifications_unread_count'), **self.auth)
        marked = self.client.post(
            reverse('api_user_notification_mark_read', args=[notification.id]),
            **self.auth,
        )
        all_read = self.client.post(reverse('api_user_notifications_mark_all_read'), **self.auth)

        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()['total_count'], 1)
        self.assertEqual(count.json()['unread_count'], 1)
        self.assertTrue(marked.json()['notification']['is_read'])
        self.assertEqual(all_read.json()['unread_count'], 0)


class AdminDashboardCRUDTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username='marketplace_staff',
            password='admin-pass',
            is_staff=True,
        )
        customer_user = User.objects.create_user(username='delete_customer')
        self.customer = UserProfile.objects.create(
            user=customer_user,
            first_name='Delete',
            last_name='Customer',
            phone='9555500001',
        )
        self.default_address = UserAddress.objects.create(
            user=self.customer,
            full_name='Delete Customer',
            phone='9555500001',
            address_line_1='First address',
            city='Delhi',
            state='Delhi',
            pincode='110001',
            is_default=True,
        )
        self.other_address = UserAddress.objects.create(
            user=self.customer,
            full_name='Delete Customer',
            phone='9555500001',
            address_line_1='Second address',
            city='Delhi',
            state='Delhi',
            pincode='110002',
        )
        vendor_user = User.objects.create_user(username='delete_vendor')
        self.vendor = VendorProfile.objects.create(
            user=vendor_user,
            business_name='Delete Vendor',
            owner_name='Vendor Owner',
            phone='9555500002',
            status='APPROVED',
        )
        self.category = Category.objects.create(name='Delete Category', status='ACTIVE')
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name='Delete Product',
            sku='ADMIN-DELETE-1',
            price='100.00',
            stock_quantity=2,
        )
        self.order = Order.objects.create(
            customer=self.customer,
            customer_name=self.customer.full_name,
            customer_phone=self.customer.phone,
            shipping_address='First address',
            shipping_city='Delhi',
            shipping_state='Delhi',
            shipping_pincode='110001',
            total_amount='100.00',
        )
        self.payout = VendorPayout.objects.create(
            vendor=self.vendor,
            amount='50.00',
            bank_name='Test Bank',
            account_number='1234567890',
            ifsc_code='TEST0001234',
        )

    def test_custom_admin_and_admin_api_require_staff(self):
        dashboard_url = reverse('admin_dashboard')
        api_url = reverse('api_admin_product_list')
        self.assertEqual(self.client.get(dashboard_url).status_code, 302)
        self.assertEqual(self.client.get(api_url).status_code, 401)

        regular_user = User.objects.create_user(username='not_staff', password='user-pass')
        self.client.force_login(regular_user)
        self.assertEqual(self.client.get(dashboard_url).status_code, 302)
        self.assertEqual(self.client.get(api_url).status_code, 403)

        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(dashboard_url).status_code, 200)
        self.assertEqual(self.client.get(api_url).status_code, 200)

    def test_staff_can_render_all_dynamic_crud_pages_and_django_editors(self):
        self.client.force_login(self.admin_user)
        page_names = [
            'admin_customers', 'admin_addresses', 'admin_vendors', 'admin_vendor_approval',
            'admin_categories', 'admin_products', 'admin_product_approval', 'admin_orders',
            'admin_payments', 'admin_commissions', 'admin_order_requests',
            'admin_notifications', 'admin_notification_add',
        ]
        for page_name in page_names:
            with self.subTest(page=page_name):
                self.assertEqual(self.client.get(reverse(page_name)).status_code, 200)

        add_pages = [
            'admin_category_add',
            'admin_banner_add',
            'admin_vendor_add',
            'admin_product_add',
            'admin:nainjyoti_userprofile_add',
            'admin:nainjyoti_useraddress_add',
            'admin:nainjyoti_order_add',
            'admin:nainjyoti_vendorpayout_add',
        ]
        for page_name in add_pages:
            with self.subTest(page=page_name):
                self.assertEqual(self.client.get(reverse(page_name)).status_code, 200)

        self.assertContains(self.client.get(reverse('admin_product_add')), 'Add on behalf of vendor')

    def test_admin_and_api_category_crud_lifecycle(self):
        self.client.force_login(self.admin_user)

        # 1. GET add category page renders 200
        get_add = self.client.get(reverse('admin_category_add'))
        self.assertEqual(get_add.status_code, 200)

        # 2. POST with empty name re-renders with error
        empty_post = self.client.post(reverse('admin_category_add'), {'name': '  ', 'description': ''})
        self.assertEqual(empty_post.status_code, 200)
        self.assertContains(empty_post, 'Category name is required')

        # 3. POST valid category creates record and redirects
        valid_post = self.client.post(reverse('admin_category_add'), {
            'name': 'Handmade Pottery',
            'description': 'Clay & ceramic handcrafted items',
            'status': 'ACTIVE',
        })
        self.assertRedirects(valid_post, reverse('admin_categories'))
        new_cat = Category.objects.filter(name='Handmade Pottery').first()
        self.assertIsNotNone(new_cat)
        self.assertEqual(new_cat.status, 'ACTIVE')

        # 4. POST duplicate category name re-renders with error
        dup_post = self.client.post(reverse('admin_category_add'), {
            'name': 'handmade pottery',
            'description': 'Duplicate attempt',
        })
        self.assertEqual(dup_post.status_code, 200)
        self.assertContains(dup_post, 'already exists')

        # 5. GET edit category page renders 200
        get_edit = self.client.get(reverse('admin_category_edit', args=[new_cat.id]))
        self.assertEqual(get_edit.status_code, 200)
        self.assertContains(get_edit, 'Handmade Pottery')

        # 6. POST edit updates category
        valid_edit = self.client.post(reverse('admin_category_edit', args=[new_cat.id]), {
            'name': 'Handmade Pottery & Ceramics',
            'description': 'Updated ceramics description',
            'status': 'INACTIVE',
        })
        self.assertRedirects(valid_edit, reverse('admin_categories'))
        new_cat.refresh_from_db()
        self.assertEqual(new_cat.name, 'Handmade Pottery & Ceramics')
        self.assertEqual(new_cat.status, 'INACTIVE')

        # 7. POST toggle status toggles back to ACTIVE
        toggle_res = self.client.post(reverse('admin_category_toggle_status', args=[new_cat.id]))
        self.assertRedirects(toggle_res, reverse('admin_categories'))
        new_cat.refresh_from_db()
        self.assertEqual(new_cat.status, 'ACTIVE')

        # 8. API category create endpoint
        api_create = self.client.post(
            reverse('api_category_create'),
            data=json.dumps({'name': 'Brass Decor', 'description': 'Brass art', 'status': 'ACTIVE'}),
            content_type='application/json',
        )
        self.assertEqual(api_create.status_code, 201)
        self.assertTrue(Category.objects.filter(name='Brass Decor').exists())

        # 9. API duplicate rejection
        api_dup = self.client.post(
            reverse('api_category_create'),
            data=json.dumps({'name': 'brass decor'}),
            content_type='application/json',
        )
        self.assertEqual(api_dup.status_code, 400)

    def test_admin_can_edit_block_and_unblock_vendor_access(self):
        self.vendor.user.set_password('vendor-pass')
        self.vendor.user.save(update_fields=['password'])
        self.client.force_login(self.admin_user)

        edit_response = self.client.post(reverse('admin_vendor_edit', args=[self.vendor.id]), {
            'business_name': 'Updated Vendor Store',
            'owner_name': 'Updated Owner',
            'email': 'updated-vendor@example.com',
            'phone': '9555500099',
            'status': 'APPROVED',
            'business_type': 'Manufacturer',
            'category': 'Clothing',
        })
        self.assertRedirects(edit_response, reverse('admin_vendors'))
        self.vendor.refresh_from_db()
        self.vendor.user.refresh_from_db()
        self.assertEqual(self.vendor.business_name, 'Updated Vendor Store')
        self.assertEqual(self.vendor.user.email, 'updated-vendor@example.com')

        token = self.vendor.auth_token
        blocked = self.client.post(reverse('admin_vendor_toggle_block', args=[self.vendor.id]))
        self.assertRedirects(blocked, reverse('admin_vendors'))
        self.vendor.refresh_from_db()
        self.vendor.user.refresh_from_db()
        self.assertEqual(self.vendor.status, 'BLOCKED')
        self.assertFalse(self.vendor.user.is_active)

        api_response = self.client.get(
            reverse('api_vendor_profile'),
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertIn(api_response.status_code, (401, 403))

        unblocked = self.client.post(reverse('admin_vendor_toggle_block', args=[self.vendor.id]))
        self.assertRedirects(unblocked, reverse('admin_vendors'))
        self.vendor.refresh_from_db()
        self.vendor.user.refresh_from_db()
        self.assertEqual(self.vendor.status, 'APPROVED')
        self.assertTrue(self.vendor.user.is_active)

    def test_admin_product_form_creates_product_for_selected_vendor(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin_product_add'), {
            'vendor_id': str(self.vendor.id),
            'category_id': str(self.category.id),
            'name': 'Admin Created Shirt',
            'sku': 'ADMIN-SHIRT-001',
            'price': '999.00',
            'discount_price': '799.00',
            'stock_quantity': '12',
            'low_stock_threshold': '3',
            'unit': 'Piece',
            'description': 'Created by admin for the selected vendor.',
            'status': 'ACTIVE',
            'is_approved': 'on',
        })
        self.assertRedirects(response, reverse('admin_products'))
        created = Product.objects.get(sku='ADMIN-SHIRT-001')
        self.assertEqual(created.vendor, self.vendor)
        self.assertEqual(created.category, self.category)
        self.assertTrue(created.is_approved)
        self.assertEqual(created.stock_quantity, 12)
        self.assertTrue(StockLog.objects.filter(product=created, new_stock=12).exists())

    def test_admin_can_set_markup_without_changing_vendor_product_price(self):
        self.client.force_login(self.admin_user)

        response = self.client.post(reverse('admin_commissions'), {'rate_percent': '7.50'})

        self.assertRedirects(response, reverse('admin_commissions'))
        self.assertEqual(CommissionSetting.current_rate(), Decimal('7.50'))
        self.assertTrue(CommissionRateHistory.objects.filter(
            old_rate_percent=Decimal('5.00'),
            new_rate_percent=Decimal('7.50'),
            changed_by=self.admin_user,
        ).exists())
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, Decimal('100.00'))

        page = self.client.get(reverse('admin_commissions'))
        self.assertContains(page, 'Product price preview')
        self.assertContains(page, '107.50')

        customer_detail = self.client.get(reverse('api_user_product_detail', args=[self.product.id]))
        self.assertEqual(customer_detail.status_code, 200)
        self.assertEqual(customer_detail.json()['product']['price'], 107.5)
        self.assertEqual(customer_detail.json()['product']['commission_amount'], 7.5)

        invalid = self.client.post(reverse('admin_commissions'), {'rate_percent': '101'})
        self.assertRedirects(invalid, reverse('admin_commissions'))
        self.assertEqual(CommissionSetting.current_rate(), Decimal('7.50'))

    def test_admin_can_process_order_request_and_notify_customer(self):
        order_item = OrderItem.objects.create(
            order=self.order,
            vendor=self.vendor,
            product=self.product,
            product_name=self.product.name,
            product_sku=self.product.sku,
            price='100.00',
            quantity=1,
            total_price='100.00',
        )
        order_request = OrderRequest.objects.create(
            customer=self.customer,
            order=self.order,
            request_type='CANCEL',
            reason='Ordered by mistake',
        )
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('admin_order_request_update', args=[order_request.id]),
            {'status': 'COMPLETED', 'admin_notes': 'Cancellation completed by admin.'},
        )
        self.assertRedirects(response, reverse('admin_order_requests'))
        order_request.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(order_request.status, 'COMPLETED')
        self.assertEqual(self.order.status, 'CANCELLED')
        order_item.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order_item.status, 'CANCELLED')
        self.assertEqual(self.product.stock_quantity, 3)
        self.client.post(
            reverse('admin_order_request_update', args=[order_request.id]),
            {'status': 'COMPLETED', 'admin_notes': 'Repeated save must not restore stock twice.'},
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertEqual(
            StockLog.objects.filter(reference_id=f'CANCEL-{order_request.request_number}-{order_item.id}').count(),
            1,
        )
        self.assertTrue(Notification.objects.filter(
            user=self.customer,
            notification_type='CANCELLATION',
            data__request_id=order_request.id,
        ).exists())

    def test_admin_can_send_database_backed_customer_notification(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin_notification_add'), {
            'audience': 'ONE',
            'customer_id': str(self.customer.id),
            'notification_type': 'SYSTEM',
            'title': 'Account notice',
            'message': 'Your account information was updated.',
        })
        self.assertRedirects(response, reverse('admin_notifications'))
        notification = Notification.objects.get(user=self.customer, title='Account notice')
        self.assertFalse(notification.is_read)
        self.assertEqual(notification.message, 'Your account information was updated.')

    def test_comprehensive_reports_and_csv_exports_use_database_records(self):
        OrderItem.objects.create(
            order=self.order,
            vendor=self.vendor,
            product=self.product,
            product_name=self.product.name,
            product_sku=self.product.sku,
            price='100.00',
            quantity=2,
            total_price='200.00',
        )
        self.client.force_login(self.admin_user)
        report = self.client.get(reverse('admin_reports'), {'vendor_id': self.vendor.id})
        self.assertEqual(report.status_code, 200)
        self.assertContains(report, 'Marketplace performance report')
        self.assertContains(report, 'Daily sales trend')
        self.assertContains(report, 'Top vendors')
        self.assertContains(report, 'Category performance')
        self.assertEqual(report.context['total_orders'], 1)
        self.assertEqual(report.context['units_sold'], 2)
        self.assertEqual(report.context['selected_vendor'], self.vendor)

        for report_type, expected_header in (
            ('orders', 'Order number'),
            ('products', 'Product ID'),
            ('vendors', 'Vendor ID'),
            ('payments', 'Reference'),
            ('returns', 'Request number'),
            ('inventory', 'Created at'),
        ):
            with self.subTest(report_type=report_type):
                exported = self.client.get(
                    reverse('admin_reports_export'),
                    {'report': report_type, 'vendor_id': self.vendor.id},
                )
                self.assertEqual(exported.status_code, 200)
                self.assertEqual(exported['Content-Type'], 'text/csv; charset=utf-8')
                self.assertIn(expected_header, exported.content.decode('utf-8-sig'))

        invalid = self.client.get(reverse('admin_reports_export'), {'report': 'unknown'})
        self.assertEqual(invalid.status_code, 400)

    def test_delete_endpoints_are_post_only_and_apply_model_delete_rules(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(
            self.client.get(reverse('admin_category_delete', args=[self.category.id])).status_code,
            405,
        )

        self.client.post(reverse('admin_address_delete', args=[self.default_address.id]))
        self.other_address.refresh_from_db()
        self.assertTrue(self.other_address.is_default)

        self.client.post(reverse('admin_category_delete', args=[self.category.id]))
        self.product.refresh_from_db()
        self.assertIsNone(self.product.category_id)

        product_id = self.product.id
        self.client.post(reverse('admin_product_delete', args=[product_id]))
        self.assertFalse(Product.objects.filter(id=product_id).exists())

        order_id = self.order.id
        self.client.post(reverse('admin_order_delete', args=[order_id]))
        self.assertFalse(Order.objects.filter(id=order_id).exists())

        payout_id = self.payout.id
        self.client.post(reverse('admin_payout_delete', args=[payout_id]))
        self.assertFalse(VendorPayout.objects.filter(id=payout_id).exists())

        customer_id = self.customer.id
        customer_user_id = self.customer.user_id
        self.client.post(reverse('admin_customer_delete', args=[customer_id]))
        self.assertFalse(UserProfile.objects.filter(id=customer_id).exists())
        self.assertFalse(User.objects.filter(id=customer_user_id).exists())

        vendor_id = self.vendor.id
        vendor_user_id = self.vendor.user_id
        self.client.post(reverse('admin_vendor_delete', args=[vendor_id]))
        self.assertFalse(VendorProfile.objects.filter(id=vendor_id).exists())
        self.assertFalse(User.objects.filter(id=vendor_user_id).exists())

    def test_assam_crafts_branding_and_login_logo(self):
        favicon_resp = self.client.get(reverse('favicon'))
        self.assertEqual(favicon_resp.status_code, 302)
        self.assertEqual(favicon_resp['Location'], '/static/img/logo.png')

        for route_name in ('login', 'login_page', 'user_login', 'user_register', 'vendor_register'):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
                body = response.content.decode('utf-8')
                self.assertIn('/static/img/logo.png', body)
                self.assertIn('<link rel="icon" type="image/png" href="/static/img/logo.png">', body)
                self.assertIn('<title>Assam Crafts', body)
                self.assertIn('Assam', body)
                self.assertIn('Crafts', body)
                self.assertNotIn('Nainjyoti', body)

        self.client.force_login(self.admin_user)
        for route_name in ('admin_dashboard', 'admin_settings', 'admin_categories', 'admin_commissions'):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
                body = response.content.decode('utf-8')
                self.assertIn('/static/img/logo.png', body)
                self.assertIn('<link rel="icon" type="image/png" href="/static/img/logo.png">', body)
                self.assertIn('<title>Assam Crafts Admin |', body)
                self.assertNotIn('Nainjyoti', body)

        exported = self.client.get(reverse('admin_reports_export'), {'report': 'orders'})
        self.assertEqual(exported.status_code, 200)
        self.assertIn('filename="assam-crafts-orders-report-', exported['Content-Disposition'])

        self.client.force_login(self.vendor.user)
        vendor_response = self.client.get(reverse('vendor_dashboard'))
        self.assertEqual(vendor_response.status_code, 200)
        vendor_body = vendor_response.content.decode('utf-8')
        self.assertIn('/static/img/logo.png', vendor_body)
        self.assertIn('<link rel="icon" type="image/png" href="/static/img/logo.png">', vendor_body)
        self.assertIn('<title>Assam Crafts |', vendor_body)
        self.assertNotIn('Nainjyoti', vendor_body)

    def test_privacy_policy_and_play_store_account_deletion_pages(self):
        self.client.logout()
        public_routes = [
            ('privacy_policy', 'Assam Crafts | Privacy Policy'),
            ('privacy_policy_alias', 'Assam Crafts | Privacy Policy'),
            ('account_deletion', 'Assam Crafts | Account &amp; Data Deletion'),
            ('account_deletion_alias', 'Assam Crafts | Account &amp; Data Deletion'),
        ]
        for route_name, expected_title in public_routes:
            response = self.client.get(reverse(route_name))
            self.assertEqual(response.status_code, 200)
            body = response.content.decode('utf-8')
            self.assertIn(f'<title>{expected_title}</title>', body)
            self.assertIn('<link rel="icon" type="image/png" href="/static/img/logo.png">', body)
            self.assertIn('/static/img/logo.png', body)
            self.assertIn('/static/css/legal.css', body)
            self.assertNotIn('Nainjyoti', body)

        privacy_body = self.client.get(reverse('privacy_policy')).content.decode('utf-8')
        self.assertIn(reverse('account_deletion'), privacy_body)
        self.assertIn('Sukesh Kumar Roy', privacy_body)
        self.assertIn('assamcraftguwahati@gmail.com', privacy_body)
        self.assertNotIn('privacy@assamcrafts.in', privacy_body)
        self.assertNotIn('support@assamcrafts.in', privacy_body)

        deletion_body = self.client.get(reverse('account_deletion')).content.decode('utf-8')
        self.assertIn(reverse('privacy_policy'), deletion_body)
        self.assertIn('Sukesh Kumar Roy', deletion_body)
        self.assertIn('assamcraftguwahati@gmail.com', deletion_body)
        self.assertNotIn('privacy@assamcrafts.in', deletion_body)
        self.assertNotIn('support@assamcrafts.in', deletion_body)

        missing_name = self.client.post(
            reverse('account_deletion'),
            {'full_name': '', 'phone': '9876543210', 'confirm_delete': '1'},
        )
        self.assertEqual(missing_name.status_code, 200)
        missing_name_body = missing_name.content.decode('utf-8')
        self.assertIn('Please enter your full name.', missing_name_body)
        self.assertNotIn('Account Deletion Request Received', missing_name_body)

        bad_phone = self.client.post(
            reverse('account_deletion'),
            {'full_name': 'Ananya Das', 'phone': '12345', 'confirm_delete': '1'},
        )
        self.assertEqual(bad_phone.status_code, 200)
        self.assertIn(
            'Please enter a valid 10-digit registered mobile number.',
            bad_phone.content.decode('utf-8'),
        )

        missing_confirm = self.client.post(
            reverse('account_deletion'),
            {'full_name': 'Ananya Das', 'phone': '9876543210'},
        )
        self.assertEqual(missing_confirm.status_code, 200)
        self.assertIn(
            'Please tick the confirmation box to submit your deletion request.',
            missing_confirm.content.decode('utf-8'),
        )

        initial_users = User.objects.count()
        initial_profiles = UserProfile.objects.count()
        submitted = self.client.post(
            reverse('account_deletion'),
            {
                'full_name': 'Ananya Das',
                'phone': self.customer.phone,
                'email': 'ananya@example.com',
                'account_type': 'Customer (Assam Crafts App / Web)',
                'request_scope': 'Delete entire account and personal data',
                'reason': 'No longer needed',
                'confirm_delete': '1',
            },
        )
        self.assertEqual(submitted.status_code, 200)
        submitted_body = submitted.content.decode('utf-8')
        self.assertIn('Account Deletion Request Received', submitted_body)
        self.assertIn('AC-DEL-', submitted_body)
        self.assertEqual(User.objects.count(), initial_users)
        self.assertEqual(UserProfile.objects.count(), initial_profiles)

        for auth_route in ('login', 'user_login', 'user_register', 'vendor_register'):
            auth_body = self.client.get(reverse(auth_route)).content.decode('utf-8')
            self.assertIn(reverse('privacy_policy'), auth_body)
            self.assertIn(reverse('account_deletion'), auth_body)

    def test_vendor_flowchart_variants_product_approval_and_order_notifications(self):
        self.vendor.generate_new_token()
        vendor_auth = {'HTTP_AUTHORIZATION': f'Bearer {self.vendor.auth_token}'}

        # 1. Vendor creates product -> submitted for Admin Approval (is_approved=False)
        create_prod = self.client.post(
            reverse('api_vendor_product_create'),
            data=json.dumps({
                'name': 'Muga Silk Mekhela',
                'category_id': self.category.id,
                'price': '4500.00',
                'stock_quantity': 5,
            }),
            content_type='application/json',
            **vendor_auth,
        )
        self.assertEqual(create_prod.status_code, 201)
        prod_data = create_prod.json()['product']
        self.assertFalse(prod_data['is_approved'])
        product_id = prod_data['id']

        # Vendor cannot self-approve via update endpoint
        self_approve = self.client.post(
            reverse('api_vendor_product_update', args=[product_id]),
            data=json.dumps({'is_approved': True, 'price': '4600.00'}),
            content_type='application/json',
            **vendor_auth,
        )
        self.assertEqual(self_approve.status_code, 200)
        self.assertFalse(self_approve.json()['product']['is_approved'])

        # 2. Vendor manages Product Variants via vendor variant APIs
        create_var = self.client.post(
            reverse('api_vendor_product_variant_create', args=[product_id]),
            data=json.dumps({
                'color': 'Golden',
                'material': 'Muga Silk',
                'price': '4600.00',
                'sizes': [
                    {'size': 'Free Size', 'stock_quantity': 8, 'price': '4600.00'},
                    {'size': 'Custom', 'stock_quantity': 4, 'price': '4900.00'},
                ],
            }),
            content_type='application/json',
            **vendor_auth,
        )
        self.assertEqual(create_var.status_code, 201)
        self.assertEqual(create_var.json()['created_count'], 2)
        variant_id = create_var.json()['variants'][0]['id']

        list_vars = self.client.get(
            reverse('api_vendor_product_variant_list', args=[product_id]),
            **vendor_auth,
        )
        self.assertEqual(list_vars.status_code, 200)
        self.assertEqual(list_vars.json()['total_variants'], 2)

        upd_var = self.client.post(
            reverse('api_vendor_product_variant_update', args=[variant_id]),
            data=json.dumps({'stock_quantity': 12}),
            content_type='application/json',
            **vendor_auth,
        )
        self.assertEqual(upd_var.status_code, 200)
        self.assertEqual(upd_var.json()['variant']['stock_quantity'], 12)

        # 3. Vendor processes order -> customer receives notification & COD/earnings reconcile
        customer_user = User.objects.create_user(username='flow_cust')
        customer = UserProfile.objects.create(
            user=customer_user,
            first_name='Riya',
            last_name='Bora',
            phone='9777700001',
        )
        order = Order.objects.create(
            customer=customer,
            customer_name='Riya Bora',
            customer_phone='9777700001',
            shipping_address='Guwahati',
            shipping_city='Guwahati',
            shipping_state='Assam',
            shipping_pincode='781001',
            total_amount=Decimal('4600.00'),
            payment_method='COD',
            payment_status='PENDING',
            status='PENDING',
        )
        variant_obj = ProductVariant.objects.get(pk=variant_id)
        OrderItem.objects.create(
            order=order,
            product=variant_obj.product,
            variant=variant_obj,
            vendor=self.vendor,
            product_name=variant_obj.product.name,
            variant_title=variant_obj.title,
            product_sku=variant_obj.sku,
            price=Decimal('4600.00'),
            vendor_unit_price=Decimal('4140.00'),
            commission_rate=Decimal('10.00'),
            commission_amount=Decimal('460.00'),
            quantity=1,
            total_price=Decimal('4600.00'),
        )

        ship_resp = self.client.post(
            reverse('api_vendor_order_status_update', args=[order.id]),
            data=json.dumps({'status': 'SHIPPED', 'courier_name': 'Delhivery', 'tracking_number': 'DLV123'}),
            content_type='application/json',
            **vendor_auth,
        )
        self.assertEqual(ship_resp.status_code, 200)

        # Ensure CSRF-enforced API clients can POST without CSRF cookie
        from django.test import Client as DjangoClient
        csrf_client = DjangoClient(enforce_csrf_checks=True)
        confirm_resp = csrf_client.post(
            reverse('api_vendor_order_status_update', args=[order.id]),
            data=json.dumps({'status': 'CONFIRMED'}),
            content_type='application/json',
            **vendor_auth,
        )
        self.assertEqual(confirm_resp.status_code, 200)
        self.assertTrue(
            Notification.objects.filter(
                user=customer, order=order, notification_type='ORDER_UPDATE'
            ).exists()
        )

        deliver_resp = self.client.post(
            reverse('api_vendor_order_status_update', args=[order.id]),
            data=json.dumps({'status': 'DELIVERED'}),
            content_type='application/json',
            **vendor_auth,
        )
        self.assertEqual(deliver_resp.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, 'DELIVERED')
        self.assertEqual(order.payment_status, 'PAID')
        self.assertTrue(
            VendorEarning.objects.filter(vendor=self.vendor, order=order, status='AVAILABLE').exists()
        )

    def test_multivendor_category_and_product_auth_and_isolation(self):
        self.vendor.generate_new_token()
        vendor_a_auth = {'HTTP_AUTHORIZATION': f'Bearer {self.vendor.auth_token}'}

        vendor_b_user = User.objects.create_user(username='vendor_b', password='Password@123')
        vendor_b = VendorProfile.objects.create(
            user=vendor_b_user,
            business_name='Brahmaputra Crafts',
            owner_name='Biren',
            phone='9888877777',
            status='APPROVED',
        )
        vendor_b.generate_new_token()
        vendor_b_auth = {'HTTP_AUTHORIZATION': f'Bearer {vendor_b.auth_token}'}

        # 1. Unauthenticated requests to vendor category endpoints must return 401
        self.client.logout()
        self.assertEqual(
            self.client.post(
                reverse('api_vendor_category_create'),
                data=json.dumps({'name': 'Private Cat'}),
                content_type='application/json',
            ).status_code,
            401,
        )
        self.assertEqual(self.client.get(reverse('api_vendor_category_list')).status_code, 401)

        # 2. Vendor A creates a category -> only Vendor A sees it
        cat_a_resp = self.client.post(
            reverse('api_vendor_category_create'),
            data=json.dumps({'name': 'Muga Silk', 'status': 'ACTIVE'}),
            content_type='application/json',
            **vendor_a_auth,
        )
        self.assertEqual(cat_a_resp.status_code, 201)
        cat_a_id = cat_a_resp.json()['category']['id']
        self.assertEqual(cat_a_resp.json()['category']['vendor_id'], self.vendor.id)

        list_a = self.client.get(reverse('api_vendor_category_list'), **vendor_a_auth)
        self.assertEqual(list_a.status_code, 200)
        self.assertEqual([c['id'] for c in list_a.json()['categories']], [cat_a_id])

        # Vendor B cannot see Vendor A's category and can create same-named category for themselves
        list_b = self.client.get(reverse('api_vendor_category_list'), **vendor_b_auth)
        self.assertEqual(list_b.status_code, 200)
        self.assertEqual(list_b.json()['categories'], [])

        cat_b_resp = self.client.post(
            reverse('api_vendor_category_create'),
            data=json.dumps({'name': 'Muga Silk', 'status': 'ACTIVE'}),
            content_type='application/json',
            **vendor_b_auth,
        )
        self.assertEqual(cat_b_resp.status_code, 201)
        cat_b_id = cat_b_resp.json()['category']['id']
        self.assertNotEqual(cat_a_id, cat_b_id)

        # Vendor B gets 403 when trying to view/update/delete Vendor A's category
        self.assertEqual(
            self.client.get(reverse('api_vendor_category_detail', args=[cat_a_id]), **vendor_b_auth).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse('api_vendor_category_update', args=[cat_a_id]),
                data=json.dumps({'name': 'Hijacked'}),
                content_type='application/json',
                **vendor_b_auth,
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('api_vendor_category_delete', args=[cat_a_id]), **vendor_b_auth).status_code,
            403,
        )

        # Vendor B cannot attach Vendor A's category to Vendor B's product
        bad_prod = self.client.post(
            reverse('api_vendor_product_create'),
            data=json.dumps({'name': 'Test Item', 'category_id': cat_a_id, 'price': '500.00'}),
            content_type='application/json',
            **vendor_b_auth,
        )
        self.assertEqual(bad_prod.status_code, 403)

        # 3. Vendor Panel & Admin Panel isolation checks
        self.client.force_login(vendor_b_user)
        v_cats_page = self.client.get(reverse('vendor_categories'))
        self.assertEqual(v_cats_page.status_code, 200)
        self.assertEqual(
            list(v_cats_page.context['categories']),
            [Category.objects.get(pk=cat_b_id)],
        )

        self.client.force_login(self.admin_user)
        admin_cats_page = self.client.get(reverse('admin_categories'), {'vendor_id': str(self.vendor.id)})
        self.assertEqual(admin_cats_page.status_code, 200)
        self.assertEqual(
            [c.id for c in admin_cats_page.context['categories']],
            [cat_a_id],
        )

    def test_vendor_variant_single_image_upload_gallery_ids_and_delete(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.vendor.generate_new_token()
        vendor_auth = {'HTTP_AUTHORIZATION': f'Bearer {self.vendor.auth_token}'}
        product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name='Silk Stole',
            price=Decimal('1200.00'),
            stock_quantity=0,
            status='ACTIVE',
            is_approved=True,
        )

        # Upload 1 image -> must produce 1 image URL and 1 gallery_images entry with real DB ID
        img1 = SimpleUploadedFile('stole1.jpg', b'fake-jpeg-bytes-1', content_type='image/jpeg')
        create_resp = self.client.post(
            reverse('api_vendor_product_variant_create', args=[product.id]),
            data={'title': 'Crimson', 'color': 'Crimson', 'price': '1200.00', 'stock_quantity': 5, 'images': img1},
            **vendor_auth,
        )
        self.assertEqual(create_resp.status_code, 201)
        var_data = create_resp.json()['variant']
        self.assertEqual(len(var_data['images']), 1)
        self.assertNotIn('gallery_images', var_data)
        self.assertNotIn('image_url', var_data)
        self.assertTrue(var_data['images'][0]['image_url'].startswith('http://testserver/media/'))
        gallery_id_1 = var_data['images'][0]['id']
        variant_id = var_data['id']

        # List variants must not include bloated color_groups duplication
        list_resp = self.client.get(
            reverse('api_vendor_product_variant_list', args=[product.id]),
            **vendor_auth,
        )
        self.assertEqual(list_resp.status_code, 200)
        self.assertNotIn('color_groups', list_resp.json())

        # Update with 1 more image -> must append 1 image (total 2), not duplicate
        img2 = SimpleUploadedFile('stole2.jpg', b'fake-jpeg-bytes-2', content_type='image/jpeg')
        upd_resp = self.client.post(
            reverse('api_vendor_product_variant_update', args=[variant_id]),
            data={'stock_quantity': 7, 'images': img2},
            **vendor_auth,
        )
        self.assertEqual(upd_resp.status_code, 200)
        upd_var = upd_resp.json()['variant']
        self.assertEqual(len(upd_var['images']), 2)
        self.assertTrue(all(item['image_url'].startswith('http://testserver/media/') for item in upd_var['images']))

        # Delete first gallery image using its real images[0].id
        del_resp = self.client.delete(
            reverse('api_vendor_variant_image_delete', args=[gallery_id_1]),
            **vendor_auth,
        )
        self.assertEqual(del_resp.status_code, 200)

        detail_resp = self.client.get(reverse('api_vendor_product_variant_detail', args=[variant_id]), **vendor_auth)
        self.assertEqual(detail_resp.status_code, 200)
        det_var = detail_resp.json()['variant']
        self.assertEqual(len(det_var['images']), 1)

    def test_admin_customer_edit_card_and_password_update(self):
        customer_user = User.objects.create_user(username='edit_cust_user', password='OldPassword1')
        customer = UserProfile.objects.create(
            user=customer_user,
            first_name='Meera',
            last_name='Sharma',
            phone='9555512345',
            email='meera@example.com',
        )
        old_token = customer.auth_token
        self.client.force_login(self.admin_user)

        page = self.client.get(reverse('admin_customers'))
        self.assertEqual(page.status_code, 200)
        page_body = page.content.decode('utf-8')
        self.assertIn('editNewPassword', page_body)
        self.assertIn('editIsActive', page_body)
        self.assertIn('editRegenerateToken', page_body)

        detail_resp = self.client.get(reverse('admin_customer_detail', args=[customer.id]))
        self.assertEqual(detail_resp.status_code, 200)
        cust_json = detail_resp.json()['customer']
        self.assertEqual(cust_json['username'], 'edit_cust_user')
        self.assertTrue(cust_json['has_password'])

        mismatch = self.client.post(
            reverse('admin_customer_edit', args=[customer.id]),
            {
                'first_name': 'Meera',
                'last_name': 'Sharma',
                'phone': '9555512345',
                'new_password': 'NewPassword1',
                'confirm_password': 'DifferentPassword1',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(mismatch.status_code, 400)

        updated = self.client.post(
            reverse('admin_customer_edit', args=[customer.id]),
            {
                'first_name': 'Meera',
                'last_name': 'Devi',
                'phone': '9555512345',
                'email': 'meera.devi@example.com',
                'is_active': 'true',
                'new_password': 'NewPassword123',
                'confirm_password': 'NewPassword123',
                'regenerate_token': 'true',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(updated.status_code, 200)
        customer_user.refresh_from_db()
        customer.refresh_from_db()
        self.assertTrue(customer_user.check_password('NewPassword123'))
        self.assertEqual(customer.last_name, 'Devi')
        self.assertNotEqual(customer.auth_token, old_token)

    def test_shadowfax_serviceability_booking_autobook_cancel_and_webhook(self):
        from unittest.mock import patch
        from .models import ShadowfaxShipment

        self.vendor.generate_new_token()
        vendor_auth = {'HTTP_AUTHORIZATION': f'Bearer {self.vendor.auth_token}'}

        # 1. Serviceability check (sandbox fallback when token not configured + live list format)
        with override_settings(SHADOWFAX_API_TOKEN=''):
            srv_resp = self.client.get(reverse('api_shadowfax_serviceability'), {'pincode': '781001'})
        self.assertEqual(srv_resp.status_code, 200)
        self.assertTrue(srv_resp.json()['serviceable'])

        class _FakeListResp:
            def __init__(self, payload, status=200):
                self._payload = json.dumps(payload).encode('utf-8')
                self.status = status
            def read(self):
                return self._payload
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        with override_settings(SHADOWFAX_API_TOKEN='test_sfx_token_123'):
            with patch('urllib.request.urlopen', return_value=_FakeListResp([{'code': 781001, 'services': ['Regular', 'Surface']}])):
                live_srv = self.client.get(reverse('api_shadowfax_serviceability'), {'pincode': '781001'})
        self.assertEqual(live_srv.status_code, 200)
        self.assertTrue(live_srv.json()['serviceable'])
        self.assertFalse(live_srv.json()['is_sandbox'])

        bad_pin = self.client.get(reverse('api_shadowfax_serviceability'), {'pincode': '123'})
        self.assertEqual(bad_pin.status_code, 400)

        # Create customer + COD order
        cust_user = User.objects.create_user(username='sfx_cust')
        cust = UserProfile.objects.create(
            user=cust_user,
            first_name='Kabir',
            last_name='Das',
            phone='9444400001',
        )
        order = Order.objects.create(
            customer=cust,
            customer_name='Kabir Das',
            customer_phone='9444400001',
            shipping_address='Panbazar',
            shipping_city='Guwahati',
            shipping_state='Assam',
            shipping_pincode='781001',
            total_amount=Decimal('1500.00'),
            payment_method='COD',
            payment_status='PENDING',
            status='PENDING',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            vendor=self.vendor,
            product_name=self.product.name,
            product_sku=self.product.sku,
            price=Decimal('1500.00'),
            vendor_unit_price=Decimal('1350.00'),
            commission_rate=Decimal('10.00'),
            commission_amount=Decimal('150.00'),
            quantity=1,
            total_price=Decimal('1500.00'),
        )

        # 2. Live-mode mocked HTTP booking via Shadowfax API
        class _FakeHTTPResp:
            def __init__(self, payload, status=200):
                self._payload = json.dumps(payload).encode('utf-8')
                self.status = status
            def read(self):
                return self._payload
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        with override_settings(SHADOWFAX_API_TOKEN='test_sfx_token_123'):
            with patch('urllib.request.urlopen', return_value=_FakeHTTPResp({'message': 'Success', 'data': {'awb_number': 'SFX987654321'}})) as mock_open:
                book_resp = self.client.post(
                    reverse('api_vendor_shadowfax_create', args=[order.id]),
                    data=json.dumps({'shipment_type': 'FORWARD'}),
                    content_type='application/json',
                    **vendor_auth,
                )
        self.assertEqual(book_resp.status_code, 201)
        sent_payload = json.loads(mock_open.call_args[0][0].data.decode('utf-8'))
        self.assertIn('pincode', sent_payload['return_details'])
        self.assertIn('price', sent_payload['product_details'][0])
        self.assertEqual(book_resp.json()['shipment']['awb_number'], 'SFX987654321')
        self.assertFalse(book_resp.json()['shipment']['is_sandbox'])

        # Customer Shadowfax track endpoint
        cust_auth = {'HTTP_AUTHORIZATION': f'Bearer {cust.auth_token}'}
        with override_settings(SHADOWFAX_API_TOKEN='test_sfx_token_123'):
            with patch('urllib.request.urlopen', return_value=_FakeHTTPResp({'message': 'Success', 'order_details': {'status': 'in_transit'}, 'tracking_details': [{'status': 'in_transit'}]})):
                cust_track = self.client.get(reverse('api_user_shadowfax_track', args=[order.id]), **cust_auth)
        self.assertEqual(cust_track.status_code, 200)
        self.assertEqual(cust_track.json()['shipment']['awb_number'], 'SFX987654321')
        self.assertEqual(cust_track.json()['shipment']['status'], 'IN_TRANSIT')

        item = order.items.first()
        self.assertEqual(item.courier_name, 'Shadowfax')
        self.assertEqual(item.tracking_number, 'SFX987654321')

        # 3. Webhook updates shipment + order to DELIVERED, reconciles COD & VendorEarning, notifies customer
        with override_settings(SHADOWFAX_WEBHOOK_SECRET='sfx_hook_secret'):
            bad_hook = self.client.post(
                reverse('api_shadowfax_webhook'),
                data=json.dumps({'awb_number': 'SFX987654321', 'status': 'DELIVERED'}),
                content_type='application/json',
            )
            self.assertEqual(bad_hook.status_code, 403)

            good_hook = self.client.post(
                reverse('api_shadowfax_webhook'),
                data=json.dumps({'awb_number': 'SFX987654321', 'status': 'DELIVERED'}),
                content_type='application/json',
                HTTP_X_SHADOWFAX_SECRET='sfx_hook_secret',
            )
        self.assertEqual(good_hook.status_code, 200)
        self.assertEqual(good_hook.json()['shipment']['status'], 'DELIVERED')
        order.refresh_from_db()
        self.assertEqual(order.status, 'DELIVERED')
        self.assertEqual(order.payment_status, 'PAID')
        self.assertTrue(VendorEarning.objects.filter(vendor=self.vendor, order=order, status='AVAILABLE').exists())
        self.assertTrue(Notification.objects.filter(user=cust, order=order, notification_type='ORDER_UPDATE').exists())

        # 4. Auto-book Shadowfax via vendor order status update on another order
        order2 = Order.objects.create(
            customer=cust,
            customer_name='Kabir Das',
            customer_phone='9444400001',
            shipping_address='Panbazar',
            shipping_city='Guwahati',
            shipping_state='Assam',
            shipping_pincode='781001',
            total_amount=Decimal('1500.00'),
            payment_method='ONLINE',
            payment_status='PAID',
            status='PENDING',
        )
        OrderItem.objects.create(
            order=order2,
            product=self.product,
            vendor=self.vendor,
            product_name=self.product.name,
            product_sku=self.product.sku,
            price=Decimal('1500.00'),
            vendor_unit_price=Decimal('1350.00'),
            commission_rate=Decimal('10.00'),
            commission_amount=Decimal('150.00'),
            quantity=1,
            total_price=Decimal('1500.00'),
        )
        with override_settings(SHADOWFAX_API_TOKEN=''):
            auto_resp = self.client.post(
                reverse('api_vendor_order_status_update', args=[order2.id]),
                data=json.dumps({'status': 'SHIPPED', 'courier_name': 'Shadowfax'}),
                content_type='application/json',
                **vendor_auth,
            )
            self.assertEqual(auto_resp.status_code, 200)
            self.assertTrue(auto_resp.json()['tracking_info']['tracking_number'].startswith('SFXTEST'))

            cancel_resp = self.client.post(
                reverse('api_vendor_shadowfax_cancel', args=[order2.id]),
                data=json.dumps({'cancel_remarks': 'Test cancel'}),
                content_type='application/json',
                **vendor_auth,
            )
            self.assertEqual(cancel_resp.status_code, 200)
            self.assertEqual(cancel_resp.json()['shipment']['status'], 'CANCELLED')

    def test_admin_orders_and_payments_consoles(self):
        self.client.force_login(self.admin_user)
        cust_user = User.objects.create_user(username='adm_op_cust')
        cust = UserProfile.objects.create(
            user=cust_user,
            first_name='Neha',
            last_name='Kalita',
            phone='9333300001',
            email='neha@example.com',
        )
        order = Order.objects.create(
            customer=cust,
            customer_name='Neha Kalita',
            customer_phone='9333300001',
            customer_email='neha@example.com',
            shipping_address='Zoo Road',
            shipping_city='Guwahati',
            shipping_state='Assam',
            shipping_pincode='781024',
            total_amount=Decimal('2200.00'),
            payment_method='COD',
            payment_status='PENDING',
            status='PENDING',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            vendor=self.vendor,
            product_name=self.product.name,
            product_sku=self.product.sku,
            price=Decimal('2200.00'),
            vendor_unit_price=Decimal('1980.00'),
            commission_rate=Decimal('10.00'),
            commission_amount=Decimal('220.00'),
            quantity=1,
            total_price=Decimal('2200.00'),
        )
        tx = PaymentTransaction.objects.create(
            order=order,
            customer=cust,
            method='COD',
            amount=Decimal('2200.00'),
            status='PENDING',
        )
        payout = VendorPayout.objects.create(
            vendor=self.vendor,
            amount=Decimal('1000.00'),
            bank_name='SBI',
            account_number='123456789012',
            ifsc_code='SBIN0001234',
            status='PENDING',
        )

        # Orders page has KPI cards & NO add/edit/delete buttons
        orders_page = self.client.get(reverse('admin_orders'))
        self.assertEqual(orders_page.status_code, 200)
        orders_html = orders_page.content.decode('utf-8')
        self.assertIn('Gross Order Value', orders_html)
        self.assertNotIn('Add order', orders_html)
        self.assertNotIn('title="Delete order"', orders_html)

        # Order detail JSON dossier returns full customer, payment, items, commission, and vendor info
        dossier_resp = self.client.get(reverse('admin_order_detail_json', args=[order.id]))
        self.assertEqual(dossier_resp.status_code, 200)
        dossier = dossier_resp.json()['order']
        self.assertEqual(dossier['payment']['reference'], tx.reference)
        self.assertEqual(len(dossier['items']), 1)
        self.assertEqual(len(dossier['vendors']), 1)
        self.assertFalse(dossier['vendors'][0]['has_active_shipment'])

        # Admin one-click Shadowfax booking (sandbox mode)
        with self.settings(SHADOWFAX_API_TOKEN=''):
            sfx_book = self.client.post(
                reverse('admin_order_shadowfax_book', args=[order.id]),
                {'action': 'create', 'vendor_id': self.vendor.id},
            )
            self.assertRedirects(sfx_book, reverse('admin_orders'))
        dossier_after = self.client.get(reverse('admin_order_detail_json', args=[order.id])).json()['order']
        self.assertTrue(dossier_after['vendors'][0]['has_active_shipment'])
        self.assertEqual(len(dossier_after['shadowfax_shipments']), 1)

        # Admin status update reconciles COD payment & creates earning + notification
        upd_resp = self.client.post(
            reverse('admin_order_update_status', args=[order.id]),
            {'status': 'DELIVERED', 'courier_name': 'Shadowfax', 'tracking_number': 'SF112233'},
        )
        self.assertRedirects(upd_resp, reverse('admin_orders'))
        order.refresh_from_db()
        self.assertEqual(order.status, 'DELIVERED')
        self.assertEqual(order.payment_status, 'PAID')
        self.assertTrue(VendorEarning.objects.filter(vendor=self.vendor, order=order, status='AVAILABLE').exists())

        # Payments page shows both tabs with NO add/edit/delete buttons
        tx_page = self.client.get(reverse('admin_payments'), {'tab': 'transactions'})
        self.assertEqual(tx_page.status_code, 200)
        tx_html = tx_page.content.decode('utf-8')
        self.assertIn(tx.reference, tx_html)
        self.assertNotIn('Add payout', tx_html)
        self.assertNotIn('title="Delete payout"', tx_html)

        pay_page = self.client.get(reverse('admin_payments'), {'tab': 'payouts'})
        self.assertEqual(pay_page.status_code, 200)
        self.assertIn(payout.payout_number, pay_page.content.decode('utf-8'))

        # Admin settles payout with UTR
        settle_resp = self.client.post(
            reverse('admin_payout_update', args=[payout.id]),
            {'status': 'COMPLETED', 'utr_number': 'SBI261223001', 'admin_notes': 'NEFT settled'},
        )
        self.assertRedirects(settle_resp, f"{reverse('admin_payments')}?tab=payouts")
        payout.refresh_from_db()
        self.assertEqual(payout.status, 'COMPLETED')
        self.assertEqual(payout.utr_number, 'SBI261223001')
        self.assertIsNotNone(payout.processed_at)

    def test_return_request_photo_upload_and_admin_display(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        cust_user = User.objects.create_user(
            username='return_tester',
            email='return.tester@example.com',
            password='Test@1234',
        )
        customer = UserProfile.objects.create(
            user=cust_user,
            first_name='Return',
            last_name='Tester',
            phone='9800001122',
            email='return.tester@example.com',
        )
        token = customer.generate_new_token()

        order = Order.objects.create(
            customer=customer,
            customer_name=customer.full_name,
            customer_phone=customer.phone,
            customer_email=customer.email,
            shipping_address='Guwahati Main Road',
            shipping_city='Guwahati',
            shipping_state='Assam',
            shipping_pincode='781001',
            total_amount=Decimal('1200.00'),
            payment_method='ONLINE',
            payment_status='PAID',
            status='DELIVERED',
        )
        item = OrderItem.objects.create(
            order=order,
            product=self.product,
            vendor=self.vendor,
            product_name=self.product.name,
            product_sku=self.product.sku,
            quantity=1,
            price=Decimal('1200.00'),
            total_price=Decimal('1200.00'),
            status='DELIVERED',
        )

        # 1x1 valid PNG bytes
        png_bytes = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00'
            b'\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        photo1 = SimpleUploadedFile('damage_front.png', png_bytes, content_type='image/png')
        photo2 = SimpleUploadedFile('damage_side.png', png_bytes, content_type='image/png')

        resp = self.client.post(
            reverse('api_user_order_request_create', args=[order.id]),
            {
                'request_type': 'RETURN',
                'order_item_id': item.id,
                'reason': 'Item arrived damaged',
                'details': 'Cracked corner upon opening.',
                'images': [photo1, photo2],
            },
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data['success'])
        self.assertEqual(len(data['request']['images']), 2)
        self.assertEqual(len(data['request']['evidence_photos']), 2)
        self.assertIn('/media/order_requests/photos/', data['request']['images'][0])

        # List API also includes photos
        list_resp = self.client.get(
            reverse('api_user_order_request_list'),
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json()['requests'][0]['images']), 2)

        # Admin returns page renders proof thumbnails & lightbox trigger
        self.client.force_login(self.admin_user)
        returns_page = self.client.get(reverse('admin_order_requests'))
        self.assertEqual(returns_page.status_code, 200)
        html = returns_page.content.decode('utf-8')
        self.assertIn('proof-thumb-btn', html)
        self.assertIn('/media/order_requests/photos/', html)
        self.assertIn('2 photos', html)

        # Admin order dossier JSON also includes return proof photos
        dossier_resp = self.client.get(reverse('admin_order_detail_json', args=[order.id]))
        self.assertEqual(dossier_resp.status_code, 200)
        dossier_reqs = dossier_resp.json()['order']['requests']
        self.assertEqual(len(dossier_reqs[0]['images']), 2)

        # Vendor returns page also shows the request, proof photos, and allows decision update
        self.vendor.status = 'APPROVED'
        self.vendor.save(update_fields=['status'])
        session = self.client.session
        session['vendor_id'] = self.vendor.id
        session['role'] = 'vendor'
        session.save()
        if self.vendor.user:
            self.client.force_login(self.vendor.user)
        v_returns = self.client.get(reverse('vendor_returns'))
        self.assertEqual(v_returns.status_code, 200)
        v_html = v_returns.content.decode('utf-8')
        self.assertIn('proof-thumb-btn', v_html)
        self.assertIn('2 photos', v_html)
        req_obj = OrderRequest.objects.get(order=order)
        v_upd = self.client.post(
            reverse('vendor_return_update', args=[req_obj.id]),
            {'status': 'APPROVED', 'admin_notes': 'Approved return pickup.'},
        )
        self.assertRedirects(v_upd, reverse('vendor_returns'))
        req_obj.refresh_from_db()
        self.assertEqual(req_obj.status, 'APPROVED')
