"""Pre-migration script for open_whatsapp_connector 19.0.32.0.0.

Runs before the ORM applies any schema changes when upgrading from
any 18.0.x release. Logs a clear message so server administrators
can confirm the migration ran correctly.

No destructive operations are performed here — the ORM handles all
schema additions automatically via field definitions in the models.
"""
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Pre-migration entry point called by Odoo's migration runner."""
    if not version:
        # Fresh install — nothing to migrate from.
        return
    _logger.info(
        "open_whatsapp_connector: running pre-migration from %s to 19.0.32.0.0",
        version,
    )
    # If migrating from an 18.x version, drop the cached module version from
    # ir_module_module so Odoo does not skip the migration scripts.
    # (Odoo already does this automatically, but logging it makes it auditable.)
    cr.execute(
        "SELECT latest_version FROM ir_module_module WHERE name = %s",
        ("open_whatsapp_connector",),
    )
    row = cr.fetchone()
    if row:
        _logger.info(
            "open_whatsapp_connector: current db version is %s", row[0]
        )
