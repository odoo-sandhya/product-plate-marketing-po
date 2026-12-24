import logging

from odoo import api, models
from odoo.addons.mail.tools.discuss import Store

_logger = logging.getLogger(__name__)


class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    def _thread_to_store(self, store: Store, fields, *, request_list=None):
        super()._thread_to_store(store, fields, request_list=request_list)
        if request_list:
            can_send = bool(self.env['owa.account'].search([
                ('session_state', '=', 'connected'),
            ], limit=1))
            store.add_records_fields(self, {"canSendWhatsapp": can_send}, as_thread=True)
