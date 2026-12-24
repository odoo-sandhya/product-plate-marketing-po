# -*- coding: utf-8 -*-

from odoo import models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def _create_advance_lots(self):
        """Create stock.lot records in advance on PO confirmation for lot/serial-tracked products."""
        IrSequence = self.env["ir.sequence"]
        StockLot = self.env["stock.lot"]
        for order in self.filtered(lambda po: po.state == "purchase"):
            for line in order.order_line:
                product = line.product_id
                if (
                    not product
                    or product.type != "consu"
                    or product.tracking not in ("lot", "serial")
                    or line.lot_ids
                    or line.display_type
                ):
                    continue
                company = line.company_id or order.company_id or self.env.company
                product_sku = (product.default_code or "").strip()
                lot_count = 1 if product.tracking == "lot" else max(1, int(round(line.product_uom_qty)))
                created_lots = StockLot
                for _i in range(lot_count):
                    odoo_lot_seq = IrSequence.with_company(company).next_by_code("stock.lot.serial") or "0000001"
                    lot_name = "/".join(part for part in (line.lot_sequence, product_sku, odoo_lot_seq) if part)
                    created_lots |= StockLot.create({
                        "name": lot_name,
                        "product_id": product.id,
                        "company_id": company.id,
                        "lot_length": line.lot_length,
                        "lot_width": line.lot_width,
                        "lot_height": line.lot_height,
                    })
                line.lot_ids = [(6, 0, created_lots.ids)]

    def _allocate_advance_lots_to_pickings(self):
        """Pre-allocate the PO line's advance lot onto incoming receipt move lines."""
        for order in self.filtered(lambda po: po.state == "purchase"):
            pickings = order.picking_ids.filtered(
                lambda p: p.state not in ("done", "cancel")
                and p.picking_type_id.code == "incoming"
            )
            pickings._allocate_po_advance_lots()

    def _create_picking(self):
        self._create_advance_lots()
        res = super()._create_picking()
        self._allocate_advance_lots_to_pickings()
        return res
