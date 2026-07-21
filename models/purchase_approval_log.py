from odoo import fields, models


class PurchaseApprovalLog(models.Model):
    _name = 'purchase.approval.log'
    _description = 'Purchase Order Approval Log'
    _order = 'create_date desc, id desc'

    order_id = fields.Many2one(
        'purchase.order', string='Purchase Order',
        required=True, ondelete='cascade', index=True,
    )
    level = fields.Selection(
        selection=[
            ('officer', 'Procurement Officer'),
            ('manager', 'Procurement Manager'),
            ('accountant', 'Accountant'),
        ],
        string='Level', required=True,
    )
    decision = fields.Selection(
        selection=[
            ('submit', 'Submitted'),
            ('approve', 'Approved'),
            ('forward', 'Forwarded to Accountant'),
            ('reject', 'Rejected'),
        ],
        string='Decision', required=True,
    )
    user_id = fields.Many2one(
        'res.users', string='Performed By',
        default=lambda self: self.env.user, required=True,
    )
    note = fields.Text(string='Note')
