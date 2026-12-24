# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class MarketingHistory(models.Model):
    _name = "marketing.history"
    _description = "Marketing WhatsApp History"
    _order = "date desc, id desc"

    name = fields.Char(string="Subject / Campaign", required=True)
    date = fields.Datetime(string="Date", default=fields.Datetime.now, readonly=True)
    user_id = fields.Many2one(
        "res.users",
        string="Sent By",
        default=lambda self: self.env.user,
        readonly=True,
    )
    account_id = fields.Many2one(
        "owa.account",
        string="WhatsApp Account",
        default=lambda self: self.env["owa.account"].search([], limit=1),
    )
    status = fields.Selection(
        [
            ("draft", "Draft"),
            ("sent", "Sent"),
            ("partial", "Partially Sent"),
            ("failed", "Failed"),
        ],
        string="Status",
        default="draft",
    )
    message = fields.Text(string="Message")
    lot_ids = fields.Many2many(
        "stock.lot",
        "marketing_history_lot_rel",
        "history_id",
        "lot_id",
        string="Product Lots",
    )
    product_ids = fields.Many2many(
        "product.product",
        "marketing_history_product_rel",
        "history_id",
        "product_id",
        string="Products",
    )
    partner_ids = fields.Many2many(
        "res.partner",
        "marketing_history_partner_rel",
        "history_id",
        "partner_id",
        string="Saved Contacts",
    )
    phone_numbers = fields.Text(
        string="Unsaved Phone Numbers",
        help="Direct phone numbers entered without a saved contact.",
    )
    attachment_ids = fields.Many2many(
        "ir.attachment",
        "marketing_history_attachment_rel",
        "history_id",
        "attachment_id",
        string="Attachments",
    )
    line_ids = fields.One2many(
        "marketing.history.line",
        "history_id",
        string="Recipient Logs",
        copy=True,
    )
    owa_message_ids = fields.One2many(
        "owa.message",
        "marketing_history_id",
        string="WhatsApp Messages",
    )

    recipient_count = fields.Integer(
        string="Recipients",
        compute="_compute_counts",
        store=True,
    )
    sent_count = fields.Integer(
        string="Sent",
        compute="_compute_counts",
        store=True,
    )
    failed_count = fields.Integer(
        string="Failed",
        compute="_compute_counts",
        store=True,
    )

    @api.depends("line_ids", "line_ids.state")
    def _compute_counts(self):
        for rec in self:
            rec.recipient_count = len(rec.line_ids)
            rec.sent_count = len(rec.line_ids.filtered(lambda l: l.state == "sent"))
            rec.failed_count = len(rec.line_ids.filtered(lambda l: l.state == "failed"))

    def action_view_owa_messages(self):
        self.ensure_one()
        return {
            "name": _("WhatsApp Messages"),
            "type": "ir.actions.act_window",
            "res_model": "owa.message",
            "view_mode": "list,form",
            "domain": [("marketing_history_id", "=", self.id)],
        }


class MarketingHistoryLine(models.Model):
    _name = "marketing.history.line"
    _description = "Marketing History Recipient Line"
    _order = "id desc"

    history_id = fields.Many2one(
        "marketing.history",
        string="History",
        required=True,
        ondelete="cascade",
        index=True,
    )
    date = fields.Datetime(related="history_id.date", string="Date", store=True)
    user_id = fields.Many2one(related="history_id.user_id", string="Sent By", store=True)
    partner_id = fields.Many2one(
        "res.partner",
        string="Contact",
        ondelete="set null",
    )
    recipient_display = fields.Char(
        string="Recipient",
        compute="_compute_recipient_display",
        store=True,
    )
    mobile = fields.Char(string="Phone Number", required=True)
    is_unsaved = fields.Boolean(
        string="Unsaved Number",
        compute="_compute_recipient_display",
        store=True,
    )
    message = fields.Text(string="Message")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("sent", "Sent"),
            ("failed", "Failed"),
        ],
        string="Status",
        default="draft",
    )
    error_message = fields.Char(string="Error Details")
    owa_message_id = fields.Many2one(
        "owa.message",
        string="WhatsApp Message",
        ondelete="set null",
    )

    @api.depends("partner_id", "partner_id.name", "mobile")
    def _compute_recipient_display(self):
        for line in self:
            if line.partner_id:
                line.recipient_display = line.partner_id.name
                line.is_unsaved = False
            else:
                line.recipient_display = line.mobile or _("Unknown")
                line.is_unsaved = True
