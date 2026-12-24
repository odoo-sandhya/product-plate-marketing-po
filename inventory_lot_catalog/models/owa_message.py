# -*- coding: utf-8 -*-

from odoo import fields, models


class OwaMessage(models.Model):
    _inherit = "owa.message"

    marketing_history_id = fields.Many2one(
        "marketing.history",
        string="Marketing History",
        ondelete="set null",
        index=True,
    )
