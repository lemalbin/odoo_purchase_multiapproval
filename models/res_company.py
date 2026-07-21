from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    single_operator_purchase = fields.Boolean(
        string='Single-operator Purchase Mode',
        help='When enabled, the Procurement Manager can create AND confirm '
             'purchase orders directly (draft -> Purchase Order) without the '
             'separate "Submit for Approval" step. Intended for single-operator '
             'shops where one person runs the whole purchase flow. Leave OFF to '
             'keep the two-player accountant -> manager approval separation.')
