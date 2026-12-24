# -*- coding: utf-8 -*-

from odoo import fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    lot_length = fields.Float(string="Length")
    lot_width = fields.Float(string="Width")
    lot_height = fields.Float(string="Height")
