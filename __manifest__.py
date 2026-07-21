{
    'name': 'Purchase Multi-Level Approval',
    'version': '18.0.1.0.0',
    'category': 'Inventory/Purchase',
    'summary': 'Sequential purchase approval: Procurement Officer -> Procurement Manager -> Accountant',
    'description': """
Purchase Multi-Level Approval
=============================
Adds a sequential approval workflow on Purchase Orders:

1. Procurement Officer (Purchase / User) submits the order for approval.
2. Procurement Manager (new dedicated group) approves.
3. Accountant (Invoicing / Accountant) gives final approval, which confirms
   the order — generating the receipt and unlocking vendor billing & payment.

Features:
 * Dedicated ``Procurement Manager`` security group.
 * Full approval audit log (who / when / decision / note).
 * Rejection with mandatory reason at any approval stage.
 * Email notifications to the next approver (stubbed — enable once SMTP is set).
""",
    'author': 'CodeNest Tanzania',
    'website': 'https://codenest.co.tz',
    'license': 'LGPL-3',
    'depends': ['purchase', 'account', 'stock', 'purchase_stock'],
    'data': [
        'security/purchase_approval_groups.xml',
        'security/ir.model.access.csv',
        'data/mail_template.xml',
        'wizard/purchase_approval_reject_views.xml',
        'views/purchase_order_views.xml',
        'views/res_config_settings_views.xml',
        'views/stock_picking_views.xml',
    ],
    'post_init_hook': '_set_existing_po_approved',
    'installable': True,
    'application': False,
}
