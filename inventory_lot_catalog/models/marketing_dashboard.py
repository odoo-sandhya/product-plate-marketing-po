# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MarketingDashboard(models.AbstractModel):
    _name = "marketing.dashboard"
    _description = "Marketing Dashboard"

    @api.model
    def get_dashboard_data(
        self,
        search="",
        category_ids=None,
        product_tmpl_ids=None,
        attribute_value_ids=None,
        in_stock_only=True,
        lot_length=None,
        lot_width=None,
        lot_height=None,
        min_qty=None,
        max_qty=None,
    ):
        """Return KPIs, quick filter options, and product lot items for the Marketing Dashboard."""
        search = (search or "").strip()
        category_ids = [int(c) for c in (category_ids or []) if c]
        product_tmpl_ids = [int(p) for p in (product_tmpl_ids or []) if p]
        attribute_value_ids = [int(a) for a in (attribute_value_ids or []) if a]

        domain = [
            "|",
            ("company_id", "=", False),
            ("company_id", "=", self.env.company.id),
        ]

        all_lots = self.env["stock.lot"].search(domain, order="id desc", limit=500)
        search_tokens = [tok.lower() for tok in search.split() if tok]

        category_map = {}
        product_map = {}
        attribute_map = {}
        filtered_lots = []
        total_lots = 0
        in_stock_lots = 0
        total_qty = 0.0

        for lot in all_lots:
            product = lot.product_id
            if not product:
                continue
            if search_tokens:
                attr_names = " ".join(
                    ptav.name or ""
                    for ptav in product.product_template_attribute_value_ids
                )
                searchable = " ".join([
                    lot.name or "",
                    product.display_name or "",
                    product.name or "",
                    product.default_code or "",
                    product.barcode or "",
                    product.categ_id.complete_name if product.categ_id else "",
                    attr_names,
                ]).lower()
                if not all(tok in searchable for tok in search_tokens):
                    continue
            qty = lot.product_qty
            total_lots += 1
            if qty > 0:
                in_stock_lots += 1

            if in_stock_only and qty <= 0:
                continue
            if lot_length is not None and lot_length != "" and lot.lot_length != float(lot_length):
                continue
            if lot_width is not None and lot_width != "" and lot.lot_width != float(lot_width):
                continue
            if lot_height is not None and lot_height != "" and lot.lot_height != float(lot_height):
                continue
            if min_qty is not None and min_qty != "" and qty < float(min_qty):
                continue
            if max_qty is not None and max_qty != "" and qty > float(max_qty):
                continue

            categ = product.categ_id
            if categ:
                if categ.id not in category_map:
                    category_map[categ.id] = {
                        "id": categ.id,
                        "name": categ.complete_name or categ.name,
                        "count": 0,
                    }
                category_map[categ.id]["count"] += 1

            tmpl = product.product_tmpl_id
            if tmpl:
                if tmpl.id not in product_map:
                    product_map[tmpl.id] = {
                        "id": tmpl.id,
                        "name": tmpl.name,
                        "count": 0,
                    }
                product_map[tmpl.id]["count"] += 1

            lot_attr_val_ids = set()
            for ptav in product.product_template_attribute_value_ids:
                attr = ptav.attribute_id
                val = ptav.product_attribute_value_id
                if not attr or not val:
                    continue
                lot_attr_val_ids.add(val.id)
                if attr.id not in attribute_map:
                    attribute_map[attr.id] = {
                        "id": attr.id,
                        "name": attr.name,
                        "values": {},
                    }
                if val.id not in attribute_map[attr.id]["values"]:
                    attribute_map[attr.id]["values"][val.id] = {
                        "id": val.id,
                        "name": val.name,
                        "count": 0,
                    }
                attribute_map[attr.id]["values"][val.id]["count"] += 1

            if category_ids and (not categ or categ.id not in category_ids):
                continue
            if product_tmpl_ids and (not tmpl or tmpl.id not in product_tmpl_ids):
                continue
            if attribute_value_ids and not any(aid in lot_attr_val_ids for aid in attribute_value_ids):
                continue

            total_qty += qty
            filtered_lots.append(lot)

        currency = self.env.company.currency_id
        currency_symbol = currency.symbol or ""

        items = []
        for lot in filtered_lots:
            product = lot.product_id
            tmpl = product.product_tmpl_id
            qty = lot.product_qty
            uom_name = lot.product_uom_id.name if lot.product_uom_id else (product.uom_id.name if product.uom_id else "")
            items.append({
                "id": lot.id,
                "lot_name": lot.name,
                "product_id": product.id,
                "product_tmpl_id": tmpl.id,
                "product_name": product.display_name,
                "default_code": product.default_code or "",
                "category_id": product.categ_id.id if product.categ_id else False,
                "category_name": product.categ_id.name if product.categ_id else _("Uncategorized"),
                "qty": round(qty, 2),
                "lot_length": lot.lot_length,
                "lot_width": lot.lot_width,
                "lot_height": lot.lot_height,
                "uom_name": uom_name,
                "list_price": round(product.lst_price, 2),
                "currency_symbol": currency_symbol,
                "has_image": bool(tmpl.image_128),
                "image_url": f"/web/image/product.template/{tmpl.id}/image_256" if tmpl.image_128 else "",
            })

        sent_messages = self.env["marketing.history.line"].search_count([("state", "=", "sent")])
        categories = sorted(category_map.values(), key=lambda c: c["name"])
        products = sorted(product_map.values(), key=lambda p: p["name"])
        attributes = []
        for attr in sorted(attribute_map.values(), key=lambda a: a["name"]):
            attributes.append({
                "id": attr["id"],
                "name": attr["name"],
                "values": sorted(attr["values"].values(), key=lambda v: v["name"]),
            })

        return {
            "kpis": {
                "total_lots": total_lots,
                "in_stock_lots": in_stock_lots,
                "displayed_lots": len(items),
                "total_qty": round(total_qty, 2),
                "sent_messages": sent_messages,
            },
            "categories": categories,
            "products": products,
            "attributes": attributes,
            "items": items,
        }

    @api.model
    def get_history_data(self, search="", state_filter="all", limit=100):
        """Return sent WhatsApp message history lines for the History tab."""
        search = (search or "").strip()
        domain = []
        if state_filter and state_filter != "all":
            domain.append(("state", "=", state_filter))
        if search:
            domain += [
                "|",
                "|",
                "|",
                "|",
                ("recipient_display", "ilike", search),
                ("mobile", "ilike", search),
                ("message", "ilike", search),
                ("history_id.lot_ids.name", "ilike", search),
                ("history_id.product_ids.name", "ilike", search),
            ]

        lines = self.env["marketing.history.line"].search(domain, order="id desc", limit=limit)
        result = []
        for line in lines:
            history = line.history_id
            lots_summary = ", ".join(history.lot_ids.mapped("name")) if history.lot_ids else ""
            products_summary = ", ".join(history.product_ids.mapped("display_name")) if history.product_ids else ""
            result.append({
                "id": line.id,
                "history_id": history.id,
                "date": fields.Datetime.to_string(line.date) if line.date else "",
                "user_name": line.user_id.name if line.user_id else "",
                "recipient_display": line.recipient_display or line.mobile or "",
                "mobile": line.mobile or "",
                "is_unsaved": line.is_unsaved,
                "lots_summary": lots_summary,
                "products_summary": products_summary,
                "message": line.message or "",
                "state": line.state,
                "error_message": line.error_message or "",
            })
        return {
            "lines": result,
            "total": len(result),
        }

    @api.model
    def action_open_whatsapp_wizard(self, lot_ids):
        """Open the Marketing WhatsApp Send Wizard prefilled with selected product lots."""
        if not lot_ids:
            raise UserError(_("Please select at least one product lot to send via WhatsApp."))

        lots = self.env["stock.lot"].browse([int(lid) for lid in lot_ids]).exists()
        if not lots:
            raise UserError(_("Selected product lots were not found."))

        currency_symbol = self.env.company.currency_id.symbol or ""
        lines = [_("Hello! Here are the selected product details:"), ""]
        attachments = self.env["ir.attachment"]
        seen_tmpl_ids = set()

        for idx, lot in enumerate(lots, start=1):
            product = lot.product_id
            tmpl = product.product_tmpl_id
            uom_name = lot.product_uom_id.name if lot.product_uom_id else (product.uom_id.name if product.uom_id else "")
            qty_str = f"{lot.product_qty:g} {uom_name}".strip()
            price_str = f"{currency_symbol}{product.lst_price:,.2f}" if product.lst_price else ""
            item_line = (
                f"{idx}. *{product.display_name}* | Lot: `{lot.name}`"
                f" | Size (L×W×H): {lot.lot_length:g} × {lot.lot_width:g} × {lot.lot_height:g}"
                f" | Qty: {qty_str}"
            )
            if price_str:
                item_line += f" | Price: {price_str}"
            lines.append(item_line)

            if tmpl and tmpl.image_1920 and tmpl.id not in seen_tmpl_ids:
                seen_tmpl_ids.add(tmpl.id)
                att = self.env["ir.attachment"].search([
                    ("res_model", "=", "product.template"),
                    ("res_id", "=", tmpl.id),
                    ("res_field", "=", "image_1920"),
                ], limit=1)
                if att:
                    attachments |= att
                else:
                    attachments |= self.env["ir.attachment"].create({
                        "name": f"{tmpl.name}.png",
                        "datas": tmpl.image_1920,
                        "mimetype": "image/png",
                    })

        lines.append("")
        lines.append(_("Please let us know if you need more information."))
        message = "\n".join(lines)

        view_id = self.env.ref("inventory_lot_catalog.view_marketing_whatsapp_send_wizard_form", raise_if_not_found=False)
        return {
            "name": _("Send Product Lots via WhatsApp"),
            "type": "ir.actions.act_window",
            "res_model": "marketing.whatsapp.send.wizard",
            "view_mode": "form",
            "views": [(view_id.id if view_id else False, "form")],
            "target": "new",
            "context": {
                "default_lot_ids": [(6, 0, lots.ids)],
                "default_message": message,
                "default_attachment_ids": [(6, 0, attachments.ids)] if attachments else False,
            },
        }
