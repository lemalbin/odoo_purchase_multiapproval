/** @odoo-module **/
/**
 * Approval notifications on quotations stay on screen until the user acts,
 * and carry an "Open" button that opens the quotation.
 * Other notifications keep Odoo's default behaviour.
 */
import { OutOfFocusService } from "@mail/core/common/out_of_focus_service";
import { htmlToTextContentInline } from "@mail/utils/common/format";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";

patch(OutOfFocusService.prototype, {
    async notify(message, thread) {
        const record = message.thread;
        if (record?.model !== "sale.order" || !record.id) {
            return super.notify(...arguments);
        }
        const name = record.displayName || record.name || _t("quotation");
        let close = () => {};
        close = this.notificationService.add(htmlToTextContentInline(message.body), {
            title: message.author?.name || _t("New message"),
            type: "warning",
            sticky: true,
            buttons: [
                {
                    name: _t("Open %s", name),
                    primary: true,
                    onClick: () => {
                        close();
                        this.env.services.action.doAction({
                            type: "ir.actions.act_window",
                            res_model: "sale.order",
                            res_id: record.id,
                            views: [[false, "form"]],
                            target: "current",
                        });
                    },
                },
            ],
        });
    },
});
