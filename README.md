# Workflow Automation (Odoo 18)

Maker-checker approval workflows on top of standard Odoo documents. Technical name:
**`workflow_automation`** — clone this repository into a folder with exactly that name.

```bash
git clone https://github.com/lemalbin/odoo_purchase_multiapproval.git workflow_automation
```

## Sales approval

```
Quotation ──submit (salesperson)──►  Quotation Sent / Waiting for Approval ──approve (accountant)──►  Sales Order
                                       (locked for the maker,                       │
                                        accountants notified in Odoo)     invoice ──► post ──► register payment
```

- **Maker:** a salesperson (*Sales: User – Own Documents Only*) creates a quotation and clicks
  **Submit for Approval**. The quotation is then locked and its action buttons are hidden.
- **Checker:** an accountant (*Invoicing*) receives an Odoo notification, approves (which
  confirms the order), creates the invoice and registers the payment.
- Nobody can confirm an unapproved quotation — the guard sits in the confirmation logic itself,
  so it also covers list actions, the customer portal and the API.
- Approval records are restricted with record rules in `security/sale_approval_rules.xml`.

## Purchase approval

The purchase workflow below comes from the original *Purchase Multi-Level Approval* module.

A production-grade **sequential approval workflow** for Odoo Purchase Orders, adding a
governed **Procurement Officer → Procurement Manager → Accountant** chain on top of the
native purchase flow — with a full audit trail, mandatory rejection reasons, and a
configurable single-operator mode for smaller teams.

> Built for real Tanzanian businesses and running in production. Tested on **Odoo 18**
> (also maintained for 17). Licensed LGPL-3.

---

## Why this exists

Odoo's stock purchase flow lets a single user create *and* confirm a Purchase Order — no
separation of duties. Organisations that need spending controls have no native way to say
*"a purchase must be approved by a manager, and only accounting can release it for billing."*

This module adds that governance layer **without breaking the native purchase, receipt, or
billing flow** — it wraps them, it doesn't replace them.

## The approval flow

```
Draft RFQ ──submit──►  To Approve (Manager) ──approve──►  Purchase Order (confirmed)
   ▲                          │                                   │
   └──────── reject ◄─────────┘                          receipt + vendor billing unlocked
        (mandatory reason, must be acknowledged before resubmit)
```

1. **Procurement Officer / Accountant** submits a draft RFQ for approval (validated: must
   have at least one line).
2. **Procurement Manager** (a dedicated security group) approves — which confirms the order,
   generates the receipt, and unlocks vendor billing and payment.
3. **Rejection** at any stage requires a written reason; the order returns to draft and must
   be explicitly *acknowledged* before it can be resubmitted.

## Features

- 🔐 **Dedicated `Procurement Manager` security group** with scoped access rules.
- 📝 **Immutable approval audit log** — who, when, decision, and note, for every transition.
- 🚫 **Mandatory rejection reason** via a dedicated wizard, with an acknowledge-before-resubmit gate.
- ⚙️ **Single-operator mode** (per-company setting): lets a manager run create+confirm in one
  step for small teams that don't need the full separation of duties.
- 📧 **Approver notifications** — chatter notifications out of the box, upgradeable to email
  once SMTP is configured (feature-flagged via a system parameter).
- 💳 **Per-order Billing Method override** (ordered vs received quantities) so billing behaves
  predictably regardless of the vendor's bill-control policy.
- ✅ **Safe deletion** of never-confirmed draft/rejected RFQs, while still protecting
  confirmed POs.

## Technical highlights

This module demonstrates several Odoo engineering patterns worth calling out:

- **Guarded `button_confirm` override** — a confirmed PO can only be reached through manager
  approval; direct confirmation is blocked with a clear `UserError`.
- **Privilege elevation done right** — the manager (who intentionally lacks Inventory rights)
  triggers receipt creation via a scoped `sudo()`, without granting broad access.
- **Context-aware computed role flags** (`@api.depends_context('uid')`) drive button
  visibility per user, with a guard so a director holding accounting rights isn't mistaken
  for the initiator.
- **Non-invasive report override** — printing the RFQ during the flow renders the report
  *without* advancing the native `draft → sent` state, preventing native buttons from leaking
  into the custom workflow.
- **`_compute_qty_invoiced` extension** that lets the per-order Billing Method override the
  product's bill-control policy cleanly, falling back to native behaviour when unset.

## Repository structure

```
odoo_purchase_multiapproval/
├─ models/
│  ├─ purchase_order.py          # core workflow: states, transitions, guards
│  ├─ purchase_approval_log.py   # immutable audit log model
│  ├─ res_company.py             # single-operator company setting
│  ├─ res_config_settings.py     # settings UI exposure
│  └─ stock_picking.py           # receipt/billing guards
├─ wizard/
│  └─ purchase_approval_reject.py# mandatory-reason rejection wizard
├─ security/                     # groups, access rules, record rules
├─ views/                        # PO form/list, settings, picking views
└─ data/
   └─ mail_template.xml          # approver notification templates
```

## Installation

1. Copy `odoo_purchase_multiapproval` into your Odoo addons path.
2. Update the apps list and install **Purchase Multi-Level Approval**.
3. Assign users to **Procurement Manager** / accounting groups as needed.
4. (Optional) Enable **Single-operator Purchase Mode** per company in Settings.

**Requires:** `purchase`, `account`, `stock`, `purchase_stock`.

## Screenshots

**1. Draft RFQ — Procurement Officer submits for approval**
The status bar shows the governed flow (Draft → To Approve → Purchase Order); native "Confirm"
is replaced by "Submit for Approval".

![Draft RFQ with Submit for Approval](screenshots/01-draft-submit.png)

**2. Awaiting Manager approval — Approve / Reject**
The Procurement Manager sees dedicated Approve and Reject actions.

![Manager approval stage](screenshots/02-manager-approval.png)

**3. Rejected — with a mandatory reason returned to the initiator**
A clear banner explains the order was rejected and must be acknowledged before resubmission.

![Rejected order banner](screenshots/03-rejected.png)

**4. Acknowledge changes → resubmit**
Only after ticking *Changes Acknowledged* does "Submit for Approval" reappear.

![Acknowledge and resubmit](screenshots/04-acknowledge-resubmit.png)

**5. Approved → Purchase Order confirmed**
Manager approval confirms the order, generates the receipt, and unlocks billing (Receive
Products / Create Bill).

![Confirmed purchase order](screenshots/05-confirmed-po.png)

**6. Single-operator Purchase Mode (per-company setting)**
Lets a manager create and confirm directly, skipping the submit step, for small shops.

![Single-operator setting](screenshots/06-single-operator-setting.png)

---

## About

Built by **Albin Lema** — Odoo developer & ERP consultant, founder of CodeNest Tanzania.
I build and deploy complete Odoo ERP systems in production: hospital management, payroll,
point of sale, and business-workflow modules like this one.

- 🌐 [codenest.co.tz](https://codenest.co.tz)
- 💻 [github.com/lemalbin](https://github.com/lemalbin)
- 📧 asanterabialbin@gmail.com

_This module is published as an open-source work sample. Licensed under LGPL-3._
