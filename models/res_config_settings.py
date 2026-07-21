from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    single_operator_purchase = fields.Boolean(
        related='company_id.single_operator_purchase',
        readonly=False,
        string='Single-operator Purchase Mode',
        help='Let the Procurement Manager create and confirm purchase orders '
             'directly, skipping the "Submit for Approval" step. For '
             'single-operator shops.')
