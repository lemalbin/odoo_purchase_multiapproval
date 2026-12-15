from markupsafe import Markup

from odoo import _, fields, models
from odoo.exceptions import AccessError, UserError

APPROVER_GROUP = 'account.group_account_invoice'


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    approval_state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('waiting_for_approval', 'Waiting for Approval'),
            ('approved', 'Approved'),
        ],
        string='Approval Status',
        default='draft',
        required=True,
        copy=False,
        tracking=True,
        index=True,
    )

    # ------------------------------------------------------------------
    # Maker: submit
    # ------------------------------------------------------------------
    def action_submit_for_approval(self):
        for order in self:
            if order.state not in ('draft', 'sent') or order.approval_state != 'draft':
                raise UserError(_("Only draft quotations can be submitted for approval."))
            if not order.order_line.filtered(lambda line: not line.display_type):
                raise UserError(_("Add at least one product before submitting %s.", order.name))
        self.write({'approval_state': 'waiting_for_approval'})
        # Submitting = the quotation has left the maker's hands: show it as "Quotation Sent".
        self.filtered(lambda o: o.state == 'draft').write({'state': 'sent'})
        self._notify_approvers()
        return True

    def _notify_approvers(self):
        """Post a message that lands in every accountant's Odoo Inbox."""
        approvers = self.env.ref(APPROVER_GROUP).sudo().users.filtered(
            lambda u: u.active and not u.share and u != self.env.user)
        if not approvers:
            return
        for order in self:
            order.message_post(
                body=Markup(_("Quotation <b>%s</b> was submitted for approval by %s.")) % (
                    order.name, self.env.user.name),
                partner_ids=approvers.partner_id.ids,
                message_type='comment',
                subtype_xmlid='mail.mt_comment',
            )

    # ------------------------------------------------------------------
    # Checker: approve (confirms the order)
    # ------------------------------------------------------------------
    def action_approve(self):
        if not self.env.user.has_group(APPROVER_GROUP):
            raise AccessError(_("Only accountants can approve quotations."))
        for order in self:
            if order.approval_state != 'waiting_for_approval':
                raise UserError(_("%s is not waiting for approval.", order.name))
        # Confirm first (the order is still 'waiting'), then record the approval.
        self.with_context(workflow_automation_approving=True).action_confirm()
        for order in self:
            order.message_post(body=_("Approved and confirmed by %s.", self.env.user.name))
        self.write({'approval_state': 'approved'})
        return True

    # ------------------------------------------------------------------
    # Guard: nobody confirms an unapproved order, from any path
    # (form button, list action, customer portal, API).
    # ------------------------------------------------------------------
    def _confirmation_error_message(self):
        error = super()._confirmation_error_message()
        if error:
            return error
        approving = (self.env.context.get('workflow_automation_approving')
                     and self.env.user.has_group(APPROVER_GROUP))
        if self.approval_state != 'approved' and not approving:
            return _("Quotation %s must be approved by an accountant before it can be confirmed.",
                     self.name)
        return False
