from . import models
from . import wizard


def _set_existing_po_approved(env):
    """Mark already-confirmed POs as approved so the new approval guard does not
    block legacy orders created before this module was installed."""
    orders = env['purchase.order'].search([('state', 'in', ('purchase', 'done'))])
    if orders:
        orders.write({'approval_state': 'approved'})
