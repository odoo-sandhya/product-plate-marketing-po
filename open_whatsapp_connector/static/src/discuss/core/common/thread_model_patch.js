/** @odoo-module **/

import { fields } from "@mail/core/common/record";
import { Thread } from "@mail/core/common/thread_model";
import { patch } from "@web/core/utils/patch";

// In Odoo 19 Thread uses class-property syntax (no setup()).
/** @type {import("models").Thread} */
const threadPatch = {
    // WhatsApp partner (Persona) on this channel
    whatsapp_partner_id: fields.One("res.partner"),

    // Computed: the ChannelMember whose persona is the whatsapp_partner_id
    whatsappMember: fields.One("ChannelMember", {
        /** @this {import("models").Thread} */
        compute() {
            const channelMembers = this.channel_member_ids || [];

            return (
                this.channel_type === "whatsapp" &&
                channelMembers.find((member) =>
                    member.persona?.eq(this.whatsapp_partner_id)
                )
            );
        },
    }),

    _computeOfflineMembers() {
        const res = super._computeOfflineMembers();

        if (this.channel_type === "whatsapp") {
            return res.filter((member) =>
                member.persona?.notEq(this.whatsapp_partner_id)
            );
        }

        return res;
    },

    get hasMemberList() {
        return this.channel_type === "whatsapp" || super.hasMemberList;
    },
};

patch(Thread.prototype, threadPatch);