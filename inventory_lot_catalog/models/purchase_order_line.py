# -*- coding: utf-8 -*-

from odoo import fields, models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    lot_length = fields.Float(string="Lot Length")
    lot_width = fields.Float(string="Lot Width")
    lot_height = fields.Float(string="Lot Height")
    lot_sequence = fields.Char(
        string="Lot Sequence",
        copy=False,
        readonly=False,
    )
    lot_ids = fields.Many2many(
        "stock.lot",
        string="Lots/Serial Numbers",
        copy=False,
        readonly=True,
    )
