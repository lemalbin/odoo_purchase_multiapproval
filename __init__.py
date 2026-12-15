from . import models
from . import wizard


def _post_init_mark_existing_approved(env):
    """Mark documents that were already confirmed before this module was installed
    as approved, so the new approval guards do not block legacy orders."""
    orders = env['purchase.order'].search([('state', 'in', ('purchase', 'done'))])
    if orders:
        orders.write({'approval_state': 'approved'})
    sale_orders = env['sale.order'].search([('state', '=', 'sale')])
    if sale_orders:
        sale_orders.write({'approval_state': 'approved'})
