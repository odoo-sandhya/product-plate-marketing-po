# -*- coding: utf-8 -*-

from odoo import fields, models, api


class StockPicking(models.Model):
    _inherit = "stock.picking"

    lot_count = fields.Integer(
        string="Lots Count",
        compute="_compute_lot_count",
    )

    @api.depends('move_line_ids')
    def _compute_lot_count(self):
        for picking in self:
            picking.lot_count = len(picking.move_line_ids.mapped("lot_id"))

    def action_view_lots(self):
        self.ensure_one()
        lots = self.move_line_ids.mapped("lot_id")
        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_production_lot_form")
        if len(lots) == 1:
            action["views"] = [(self.env.ref("stock.view_production_lot_form").id, "form")]
            action["res_id"] = lots.id
        else:
            action["domain"] = [("id", "in", lots.ids)]
        return action

    def _allocate_po_advance_lots(self):
        """Ensure incoming PO receipt moves allocate only the advance lot(s) from purchase.order.line."""
        StockMoveLine = self.env["stock.move.line"]
        for picking in self.filtered(lambda p: p.picking_type_id.code == "incoming" and p.state not in ("done", "cancel")):
            for move in picking.move_ids.filtered(
                lambda m: m.state not in ("done", "cancel")
                and m.product_id.tracking in ("lot", "serial")
                and m.purchase_line_id.lot_ids
            ):
                po_line = move.purchase_line_id
                lots = po_line.lot_ids
                if move.product_id.tracking == "lot":
                    lot = lots[:1]
                    if move.move_line_ids:
                        move.move_line_ids.write({
                            "lot_id": lot.id,
                            "lot_name": lot.name,
                        })
                    else:
                        vals = move._prepare_move_line_vals(quantity=move.product_uom_qty)
                        vals.update({
                            "lot_id": lot.id,
                            "lot_name": lot.name,
                        })
                        StockMoveLine.create(vals)
                else:
                    # Serial tracking: 1 unit per serial lot
                    needed = max(1, int(round(move.product_uom_qty)))
                    target_lots = lots[:needed]
                    existing_lot_ids = set(move.move_line_ids.mapped("lot_id").ids)
                    if existing_lot_ids != set(target_lots.ids):
                        move.move_line_ids.unlink()
                        for lot in target_lots:
                            vals = move._prepare_move_line_vals(quantity=1.0)
                            vals.update({
                                "lot_id": lot.id,
                                "lot_name": lot.name,
                            })
                            StockMoveLine.create(vals)

    def button_validate(self):
        self._allocate_po_advance_lots()
        return super().button_validate()
