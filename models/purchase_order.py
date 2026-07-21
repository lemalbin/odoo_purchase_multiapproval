from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    approval_state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('to_approve_manager', 'To Approve (Manager)'),
            ('rejected', 'Rejected'),
            ('approved', 'Purchase Order'),
        ],
        string='Approval Status',
        default='draft',
        copy=False,
        tracking=True,
        index=True,
    )
    approval_log_ids = fields.One2many(
        'purchase.approval.log', 'order_id', string='Approval Log', readonly=True,
    )
    rejection_reason = fields.Text(string='Rejection Reason', copy=False, readonly=True)
    rejection_acknowledged = fields.Boolean(
        string='Changes Acknowledged', copy=False,
        help='The accountant must acknowledge the requested changes before a '
             'rejected order can be resubmitted for approval.')

    bill_control_method = fields.Selection(
        selection=[
            ('receive', 'On received quantities'),
            ('purchase', 'On ordered quantities'),
        ],
        string='Billing Method',
        default='purchase',
        help='Whether vendor bills for this order are based on ordered or '
             'received quantities. Defaults to "ordered" so billing works on the '
             'ordered quantity regardless of the configured Bill Control policy; '
             'switch to "received" per order if you ever need to.')

    # Per-user role flags driving button visibility. Computed in the current
    # user's environment. 'and not is_manager' guards against a director who
    # also happens to hold accounting rights being treated as the initiator.
    approval_is_accountant = fields.Boolean(compute='_compute_approval_roles')
    approval_is_manager = fields.Boolean(compute='_compute_approval_roles')

    # Per-company toggle: when ON, the manager runs the whole flow (create +
    # confirm) without the accountant's "Submit for Approval" step. Mirrored
    # here so the form's button-visibility expressions can read it.
    single_operator_mode = fields.Boolean(
        related='company_id.single_operator_purchase')

    @api.depends('company_id')
    @api.depends_context('uid')
    def _compute_approval_roles(self):
        is_manager = self.env.user.has_group('purchase_multi_approval.group_procurement_manager')
        is_accountant = self.env.user.has_group('account.group_account_user') and not is_manager
        for order in self:
            order.approval_is_manager = is_manager
            order.approval_is_accountant = is_accountant

    x_receipt_cancelled = fields.Boolean(
        compute='_compute_x_receipt_cancelled',
        help='True when this order has incoming receipts and all of them are '
             'cancelled. Used to block billing a cancelled receipt.')

    @api.depends('picking_ids.state', 'picking_ids.picking_type_id.code')
    def _compute_x_receipt_cancelled(self):
        for order in self:
            receipts = order.picking_ids.filtered(
                lambda p: p.picking_type_id.code == 'incoming')
            order.x_receipt_cancelled = bool(receipts) and all(
                p.state == 'cancel' for p in receipts)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _log_approval(self, level, decision, note=False):
        """Append an immutable audit line (created as sudo)."""
        self.ensure_one()
        self.env['purchase.approval.log'].sudo().create({
            'order_id': self.id,
            'level': level,
            'decision': decision,
            'user_id': self.env.user.id,
            'note': note or False,
        })

    def _notify_next_approver(self, template_ref, group_xmlid):
        """Notify the approver group. Email is STUBBED: only sent when the
        parameter ``purchase_multi_approval.send_emails`` is '1' and SMTP is set.
        Otherwise a chatter note is posted to the group for a visible trail."""
        self.ensure_one()
        send = self.env['ir.config_parameter'].sudo().get_param(
            'purchase_multi_approval.send_emails', '0') == '1'
        if send and template_ref:
            template = self.env.ref(template_ref, raise_if_not_found=False)
            if template:
                template.send_mail(self.id, force_send=False)
                return
        group = self.env.ref(group_xmlid, raise_if_not_found=False)
        partners = group.users.mapped('partner_id') if group else self.env['res.partner']
        self.message_post(
            body=_('Purchase Order %s is awaiting approval.', self.name or ''),
            partner_ids=partners.ids,
        )

    # ------------------------------------------------------------------
    # Transitions
    # ------------------------------------------------------------------
    def action_submit_for_approval(self):
        """Accountant submits the RFQ to the Manager for approval."""
        for order in self:
            if order.approval_state not in ('draft', 'rejected'):
                raise UserError(_('Only draft orders can be submitted for approval.'))
            if not order.order_line:
                raise UserError(_('Add at least one product line before submitting.'))
            if order.approval_state == 'rejected' and not order.rejection_acknowledged:
                raise UserError(_('Please acknowledge the requested changes before resubmitting.'))
            order.approval_state = 'to_approve_manager'
            order.rejection_reason = False
            order.rejection_acknowledged = False
            order._log_approval('accountant', 'submit')
            order._notify_next_approver(
                'purchase_multi_approval.mail_template_notify_manager',
                'purchase_multi_approval.group_procurement_manager')
        return True

    def action_manager_confirm(self):
        """Single-operator mode: the Manager confirms a draft/rejected RFQ
        straight into a Purchase Order, skipping the accountant's submit step.
        Only available when the company has Single-operator Purchase Mode on
        and the current user is a Procurement Manager."""
        for order in self:
            if not order.single_operator_mode:
                raise UserError(_('Single-operator Purchase Mode is not enabled '
                                  'for this company.'))
            if not order.approval_is_manager:
                raise UserError(_('Only a Procurement Manager can confirm orders '
                                  'directly.'))
            if order.approval_state not in ('draft', 'rejected'):
                raise UserError(_('Only draft orders can be confirmed.'))
            if not order.order_line:
                raise UserError(_('Add at least one product line before confirming.'))
            order.approval_state = 'approved'
            order.rejection_reason = False
            order.rejection_acknowledged = False
            order._log_approval('manager', 'approve', note='Single-operator direct confirm')
            order.sudo().button_confirm()
        return True

    def action_approve_manager(self):
        """Manager approves: the RFQ is confirmed into a Purchase Order. This
        generates the receipt and unlocks billing/payment for the accountant.
        Run as sudo so the manager (who lacks Inventory rights) can trigger
        picking creation."""
        for order in self:
            if order.approval_state != 'to_approve_manager':
                raise UserError(_('This order is not awaiting Manager approval.'))
            order.approval_state = 'approved'
            order._log_approval('manager', 'approve')
            order.sudo().button_confirm()
        return True

    def action_open_reject_wizard(self):
        self.ensure_one()
        return {
            'name': _('Reject Purchase Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.approval.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_order_id': self.id},
        }

    def print_quotation(self):
        """During the approval flow, printing the RFQ must NOT advance the native
        state (draft -> sent). Otherwise the 'sent'-state native buttons (Confirm
        Order, Re-Send by Email) leak in and the buttons change just from printing.
        We render the report without touching the state."""
        flow_orders = self.filtered(lambda o: o.approval_state != 'approved')
        if flow_orders:
            return self.env.ref('purchase.report_purchase_quotation').report_action(flow_orders)
        return super().print_quotation()

    # ------------------------------------------------------------------
    # Guard
    # ------------------------------------------------------------------
    @api.ondelete(at_uninstall=False)
    def _unlink_if_cancelled(self):
        """Relax Odoo's native guard. Native blocks deleting any order that
        isn't cancelled — including draft/rejected RFQs that never became a
        real PO. Here a confirmed PO only exists at state 'purchase'/'done'
        (manager approval runs button_confirm), so RFQs in draft/sent are safe
        to delete directly without cancelling first."""
        for order in self:
            if order.state not in ('draft', 'sent', 'cancel'):
                raise UserError(_(
                    'In order to delete a confirmed purchase order, you must '
                    'cancel it first.'))

    def button_confirm(self):
        for order in self:
            if order.approval_state != 'approved':
                raise UserError(_(
                    'Purchase Order %s must be approved by the Manager before '
                    'it can be confirmed.', order.name or ''))
        return super().button_confirm()


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    @api.depends('invoice_lines.move_id.state', 'invoice_lines.quantity',
                 'qty_received', 'product_uom_qty', 'order_id.state',
                 'order_id.bill_control_method')
    def _compute_qty_invoiced(self):
        """Let the order's Billing Method override the product's bill-control
        policy: 'purchase' bills ordered quantities (bill anytime), 'receive'
        bills received quantities. Falls back to native behaviour if unset."""
        super()._compute_qty_invoiced()
        for line in self:
            method = line.order_id.bill_control_method
            if method and line.order_id.state in ('purchase', 'done'):
                if method == 'purchase':
                    line.qty_to_invoice = line.product_qty - line.qty_invoiced
                else:
                    line.qty_to_invoice = line.qty_received - line.qty_invoiced
                    