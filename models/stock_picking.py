from odoo import _, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def action_cancel(self):
        res = super().action_cancel()
        for picking in self:
            po = picking.purchase_id
            if po and picking.picking_type_id.code == 'incoming':
                # Permanent, always-visible audit trail on the purchase order.
                po.message_post(body=_(
                    'Receipt %(name)s was cancelled by %(user)s.',
                    name=picking.name or '', user=self.env.user.name))
        return res

    def action_purchase_reset_to_draft(self):
        """Bring a cancelled receipt back to life (escape the cancel dead-end):
        reset its moves to draft, re-confirm so it returns to Ready, and log it."""
        for picking in self:
            if picking.state != 'cancel':
                continue
            picking.move_ids.write({'state': 'draft'})
            picking.write({'state': 'draft'})
            po = picking.purchase_id
            if po and picking.picking_type_id.code == 'incoming':
                po.message_post(body=_(
                    'Receipt %(name)s was reset to draft by %(user)s.',
                    name=picking.name or '', user=self.env.user.name))
        # Re-confirm and reserve so the receipt lands back on "Ready".
        draft_pickings = self.filtered(lambda p: p.state == 'draft')
        draft_pickings.action_confirm()
        draft_pickings.action_assign()
        return True
