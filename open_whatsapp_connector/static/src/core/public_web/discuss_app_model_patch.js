/** @odoo-module **/

import { fields } from "@mail/core/common/record";
import { DiscussApp } from "@mail/core/public_web/discuss_app_model";

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";

// In Odoo 19 DiscussApp uses class-property syntax (no setup()).
// Patch in the `whatsapp` sidebar category as a class property.
patch(DiscussApp.prototype, {
    whatsapp: fields.One("DiscussAppCategory", {
        compute() {
            return {
                addTitle: _t("Search WhatsApp Channel"),
                extraClass: "o-mail-DiscussSidebarCategory-whatsapp",
                hideWhenEmpty: true,
                icon: "fa fa-whatsapp",
                id: "whatsapp",
                name: _t("WhatsApp"),
                sequence: 20,
                serverStateKey: "is_discuss_sidebar_category_whatsapp_open",
            };
        },
        eager: true,
    }),
});
