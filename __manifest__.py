{
    'name': 'Workflow Automation',
    'version': '18.0.2.0.0',
    'category': 'Productivity',
    'summary': 'Maker-checker approval workflows for Purchase and Sales',
    'description': """
Workflow Automation
===================
Approval workflows on top of standard Odoo documents.

Purchase (from Purchase Multi-Level Approval)
---------------------------------------------
Procurement Officer submits an RFQ, the Procurement Manager approves or
rejects it (with a reason), approval confirms the order. Full audit log.

Sales
-----
1. The salesperson (maker) creates a quotation and submits it for approval.
   From then on the quotation is locked for the maker.
2. Accountants (Invoicing users) are notified in their Odoo Inbox.
3. An accountant (checker) approves: this confirms the order. The accountant
   then creates the invoice and registers the payment.
""",
    'author': 'CodeNest Tanzania',
    'website': 'https://codenest.co.tz',
    'license': 'LGPL-3',
    'depends': ['purchase', 'account', 'stock', 'purchase_stock', 'sale_management'],
    'data': [
        'security/purchase_approval_groups.xml',
        'security/ir.model.access.csv',
        'security/sale_approval_rules.xml',
        'security/sale_approval_rules_fix.xml',
        'data/mail_template.xml',
        'wizard/purchase_approval_reject_views.xml',
        'views/purchase_order_views.xml',
        'views/res_config_settings_views.xml',
        'views/stock_picking_views.xml',
        'views/sale_order_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'workflow_automation/static/src/js/sale_approval_toast.js',
        ],
    },
    'post_init_hook': '_post_init_mark_existing_approved',
    'installable': True,
    'application': False,
}
