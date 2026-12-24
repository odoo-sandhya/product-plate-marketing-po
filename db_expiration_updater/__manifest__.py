# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Database Expiration Updater',
    'version': '1.0',
    'category': 'Technical',
    'summary': 'Automatically extends database create and expiration dates',
    'depends': ['mail'],
    'data': [
        'data/ir_cron_data.xml',
    ],
    'installable': True,
    'license': 'LGPL-3',
}
