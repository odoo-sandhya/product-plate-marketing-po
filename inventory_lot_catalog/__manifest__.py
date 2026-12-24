# -*- coding: utf-8 -*-
{
    "name": "Inventory Lot Catalog",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "summary": "Inventory Lot & Serial Catalog with Dimensions, PO Advance Lot Creation, Receipt Allocation, and WhatsApp Sharing.",
    "description": """
Inventory Lot Catalog for Odoo 19 Enterprise
============================================
- Track lot dimensions (Length, Width, Height) on Stock Lots and Purchase Order Lines.
- Automatically pre-create Lot/Serial numbers on Purchase Order confirmation using the sequence POL_lot_seq/product_sku/odoo_lot_seq.
- Automatically allocate pre-created lots/serials on Purchase Order receipts when validated.
- View allocated lots directly from a smart button on completed Stock Pickings.
- Browse products with lot/serial numbers, quantities, categories, and images in the Catalog Dashboard.
- Filter by category, stock availability, and search by lot number or product name.
- Select one or multiple product lots and send details + images via WhatsApp to saved contacts or unsaved phone numbers.
- Full History tab and menu tracking every sent WhatsApp message and delivery status.
    """,
    "author": "",
    "website": "",
    "license": "OEEL-1",
    "depends": [
        "base",
        "product",
        "stock",
        "purchase_stock",
        "mail",
        "open_whatsapp_connector",
        "sale_purchase",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "views/marketing_history_views.xml",
        "wizard/marketing_whatsapp_send_wizard_views.xml",
        "views/marketing_views.xml",
        "views/stock_lot_views.xml",
        "views/purchase_order_views.xml",
        "views/stock_picking_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "inventory_lot_catalog/static/src/components/marketing_dashboard.js",
            "inventory_lot_catalog/static/src/components/marketing_dashboard.xml",
            "inventory_lot_catalog/static/src/components/marketing_dashboard.css",
        ],
    },
    "installable": True,
    "application": True,
    "auto_install": False,
}
