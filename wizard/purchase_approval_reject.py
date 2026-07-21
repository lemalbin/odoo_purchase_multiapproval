from odoo import _, fields, models
from odoo.exceptions import UserError


class PurchaseApprovalRejectWizard(models.TransientModel):
    _name = 'purchase.approval.reject.wizard'
    _description = 'Reject Purchase Order'

    order_id = fields.Many2one('purchase.order', string='Purchase Order', required=True)
    reason = fields.Text(string='Reason for Rejection', required=True)

    def action_confirm_reject(self):
        self.ensure_one()
        order = self.order_id
        if order.approval_state != 'to_approve_manager':
            raise UserError(_('This order is not currently awaiting approval.'))
        # Manager rejects -> back to the Accountant.
        order.approval_state = 'rejected'
        order._log_approval('manager', 'reject', self.reason)
        order.rejection_reason = self.reason
        order.rejection_acknowledged = False
        order.message_post(body=_('Purchase Order rejected: %s', self.reason))
        return {'type': 'ir.actions.act_window_close'}
