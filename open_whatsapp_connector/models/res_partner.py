import logging

from odoo import api, fields, models
from odoo.addons.open_whatsapp_connector.tools.phone_validation import wa_phone_format

_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    owa_channel_count = fields.Integer(
        string="WhatsApp Channels", compute='_compute_owa_channel_count')
    owa_wa_link = fields.Char(
        string="WhatsApp link", compute='_compute_owa_wa_link',
        help="https://wa.me/<intl> link to start a chat with this contact "
             "in WhatsApp.")

    def _compute_owa_channel_count(self):
        for partner in self:
            partner.owa_channel_count = self.env['discuss.channel'].search_count([
                ('channel_type', '=', 'whatsapp'),
                ('whatsapp_partner_id', '=', partner.id),
            ])

    @api.depends('phone')
    def _compute_owa_wa_link(self):
        for partner in self:
            digits = ''.join(
                c for c in (partner.phone or '') if c.isdigit())
            if digits:
                partner.owa_wa_link = f"https://wa.me/{digits}"
            else:
                partner.owa_wa_link = False

    def _default_owa_account(self):
        return self.env['owa.account'].search(
            [('session_state', '=', 'connected')], limit=1)

    @api.model
    def _find_or_create_from_wa_number(self, number, name=None):
        """Find an existing partner by WhatsApp number or create a new one.

        :param number: WhatsApp number (digits only, no +)
        :param name: optional name for the partner
        :return: res.partner record
        """
        if not number:
            return self.env['res.partner']

        # Format for search
        formatted = wa_phone_format(self.env, '+' + number)

        # Search by phone — try exact matches first to avoid LIKE-substring
        candidates = []
        if formatted:
            candidates.append(formatted)
        candidates.append('+' + number)
        candidates.append(number)
        seen = set()
        for candidate in candidates:
            if candidate in seen:
                continue
            seen.add(candidate)
            partner = self.search([('phone', '=', candidate)], limit=1)
            if partner:
                if name and partner.name and partner.name.lstrip('+').replace(' ', '') == (
                        partner.phone or '').lstrip('+').replace(' ', ''):
                    partner.name = name
                return partner

        # Auto-create if configured
        auto_create = self.env['ir.config_parameter'].sudo().get_param(
            'open_whatsapp_connector.auto_create_contacts', 'True'
        )
        if auto_create.lower() in ('true', '1', 'yes'):
            partner = self.create({
                'name': name or f'+{number}',
                'phone': f'+{number}',
            })
            _logger.info("Auto-created partner %s for WhatsApp number %s", partner.id, number)
            return partner

        return self.env['res.partner']
