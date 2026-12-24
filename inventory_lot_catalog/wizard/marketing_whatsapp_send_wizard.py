# -*- coding: utf-8 -*-

import re
from markupsafe import escape
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MarketingWhatsAppSendWizard(models.TransientModel):
    _name = "marketing.whatsapp.send.wizard"
    _description = "Marketing WhatsApp Send Wizard"

    account_id = fields.Many2one(
        "owa.account",
        string="WhatsApp Account",
        required=True,
        default=lambda self: (
            self.env["owa.account"].search([("session_state", "=", "connected")], limit=1)
            or self.env["owa.account"].search([], limit=1)
        ),
    )
    partner_ids = fields.Many2many(
        "res.partner",
        string="Saved Contacts",
    )
    phone_numbers = fields.Text(
        string="Unsaved Phone Number(s)",
        help="Enter one or more phone numbers (with country code, e.g. +919876543210) separated by commas or new lines.",
    )
    lot_ids = fields.Many2many(
        "stock.lot",
        string="Selected Product Lots",
    )
    message = fields.Text(string="Message", required=True)
    media_file = fields.Binary(string="Extra Attachment", attachment=True)
    media_filename = fields.Char(string="Attachment Name")
    attachment_ids = fields.Many2many("ir.attachment", string="Product / Extra Attachments")

    @staticmethod
    def _parse_phone_numbers(raw_text):
        """Parse comma, semicolon, or newline separated phone numbers."""
        if not raw_text:
            return []
        parts = re.split(r"[,;\n\r]+", raw_text)
        cleaned = []
        seen = set()
        for part in parts:
            num = part.strip()
            if num and num not in seen:
                seen.add(num)
                cleaned.append(num)
        return cleaned

    def _personalize_message(self, base_message, partner=None):
        """Personalize greeting if a saved partner is provided."""
        msg = base_message or ""
        if partner and partner.name:
            if re.search(r"Hello(?:\s+[^!,\n]+)?\s*!", msg):
                msg = re.sub(r"Hello(?:\s+[^!,\n]+)?\s*!", f"Hello {partner.name}!", msg, count=1)
            elif re.search(r"Hello(?:\s+[^!,\n]+)?\s*,", msg):
                msg = re.sub(r"Hello(?:\s+[^!,\n]+)?\s*,", f"Hello {partner.name},", msg, count=1)
        return msg

    def action_send_whatsapp(self):
        self.ensure_one()
        raw_numbers = self._parse_phone_numbers(self.phone_numbers)
        if not self.partner_ids and not raw_numbers:
            raise UserError(_("Please select at least one Saved Contact or enter an Unsaved Phone Number."))

        if not self.account_id:
            raise UserError(_("Please select a WhatsApp Account."))

        if self.account_id.session_state != "connected":
            raise UserError(_(
                "WhatsApp Account '%s' is currently '%s' (not connected).\n"
                "Please connect your WhatsApp account in Open WhatsApp Connector before sending."
            ) % (self.account_id.name, self.account_id.session_state or "disconnected"))

        all_attachments = self.attachment_ids
        if self.media_file:
            extra_att = self.env["ir.attachment"].create({
                "name": self.media_filename or "whatsapp_attachment",
                "datas": self.media_file,
                "res_model": "marketing.whatsapp.send.wizard",
                "res_id": self.id,
            })
            all_attachments |= extra_att

        product_ids = self.lot_ids.mapped("product_id").ids if self.lot_ids else []
        lot_names = ", ".join(self.lot_ids.mapped("name")) if self.lot_ids else ""
        subject = _("WhatsApp: %s") % lot_names if lot_names else _("WhatsApp Marketing Message")

        history = self.env["marketing.history"].create({
            "name": subject,
            "account_id": self.account_id.id,
            "status": "draft",
            "message": self.message,
            "lot_ids": [(6, 0, self.lot_ids.ids)] if self.lot_ids else False,
            "product_ids": [(6, 0, product_ids)] if product_ids else False,
            "partner_ids": [(6, 0, self.partner_ids.ids)] if self.partner_ids else False,
            "phone_numbers": ", ".join(raw_numbers) if raw_numbers else False,
            "attachment_ids": [(6, 0, all_attachments.ids)] if all_attachments else False,
            "user_id": self.env.user.id,
        })

        # Build unified recipient list: (partner_or_False, mobile_number)
        recipients = []
        seen_mobiles = set()
        for partner in self.partner_ids:
            mobile = getattr(partner, "mobile", False) or partner.phone or ""
            recipients.append((partner, mobile))
            if mobile:
                seen_mobiles.add(mobile.strip())

        for num in raw_numbers:
            if num not in seen_mobiles:
                recipients.append((False, num))
                seen_mobiles.add(num)

        sent_count = 0
        failed_count = 0
        errors = []

        for partner, mobile in recipients:
            msg_text = self._personalize_message(self.message, partner=partner)
            recipient_label = partner.name if partner else mobile

            if not mobile:
                failed_count += 1
                err = _("No phone number configured on contact.")
                errors.append(f"{recipient_label}: {err}")
                self.env["marketing.history.line"].create({
                    "history_id": history.id,
                    "partner_id": partner.id if partner else False,
                    "mobile": "-",
                    "message": msg_text,
                    "state": "failed",
                    "error_message": err,
                })
                continue

            try:
                body_html = "<br/>".join(escape(line) for line in msg_text.splitlines())
                mail_msg = self.env["mail.message"].create({
                    "model": "marketing.history",
                    "res_id": history.id,
                    "body": body_html,
                    "attachment_ids": [(6, 0, all_attachments.ids)] if all_attachments else [],
                })

                owa_msg = self.env["owa.message"].create({
                    "wa_account_id": self.account_id.id,
                    "mobile_number": mobile,
                    "message_type": "outbound",
                    "state": "outgoing",
                    "mail_message_id": mail_msg.id,
                    "whatsapp_partner_id": partner.id if partner else False,
                    "marketing_history_id": history.id,
                })

                owa_msg._send_single_message()

                if owa_msg.state in ("sent", "delivered", "read"):
                    sent_count += 1
                    line_state = "sent"
                    err_reason = False
                else:
                    failed_count += 1
                    line_state = "failed"
                    err_reason = owa_msg.failure_reason or owa_msg.error_message or _("Dispatch failed")
                    errors.append(f"{recipient_label} ({mobile}): {err_reason}")

                self.env["marketing.history.line"].create({
                    "history_id": history.id,
                    "partner_id": partner.id if partner else False,
                    "mobile": mobile,
                    "message": msg_text,
                    "state": line_state,
                    "error_message": err_reason,
                    "owa_message_id": owa_msg.id,
                })

            except Exception as e:
                failed_count += 1
                err_str = str(e)
                errors.append(f"{recipient_label} ({mobile}): {err_str}")
                self.env["marketing.history.line"].create({
                    "history_id": history.id,
                    "partner_id": partner.id if partner else False,
                    "mobile": mobile,
                    "message": msg_text,
                    "state": "failed",
                    "error_message": err_str,
                })

        if sent_count > 0 and failed_count == 0:
            history.status = "sent"
            notif_type = "success"
            notif_msg = _("WhatsApp message sent successfully to %d recipient(s).") % sent_count
        elif sent_count > 0 and failed_count > 0:
            history.status = "partial"
            notif_type = "warning"
            notif_msg = _("Sent to %d recipient(s), failed for %d: %s") % (
                sent_count, failed_count, "; ".join(errors[:3])
            )
        else:
            history.status = "failed"
            notif_type = "danger"
            notif_msg = _("Failed to send WhatsApp message: %s") % ("; ".join(errors[:3]) or _("Unknown error"))

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("WhatsApp Marketing"),
                "message": notif_msg,
                "type": notif_type,
                "sticky": failed_count > 0,
                "next": {"type": "ir.actions.act_window_close"},
            },
        }
