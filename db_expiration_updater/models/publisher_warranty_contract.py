# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models


class PublisherWarrantyContract(models.AbstractModel):
    _inherit = 'publisher_warranty.contract'

    @api.model
    def check_database_expiration(self):
    
        IrParamSudo = self.env['ir.config_parameter'].sudo()
        current_datetime = fields.Datetime.now()
        new_expiration_datetime = current_datetime + relativedelta(years=1)
        current_create_date = fields.Datetime.to_string(current_datetime)

        expiration_date = IrParamSudo.get_param('database.expiration_date')
        expiration_reason = IrParamSudo.get_param('database.expiration_reason')
        print("================================================\n")
        print("\n================ CHECK DATABASE EXPIRATION ================")
        print(f"Current Expiration Date   : {expiration_date}")
        print(f"Current Expiration Reason : {expiration_reason}")

        if expiration_date:
            new_expiration_date = fields.Datetime.to_string(new_expiration_datetime)
            # IrParamSudo.set_param('database.create_date', current_create_date)
            IrParamSudo.set_param('database.expiration_date', new_expiration_date)

            print(f"-> [UPDATED] Expiration date extended by 1 year: '{expiration_date}' -> '{new_expiration_date}'")
            print("\n========== CHECK DATABASE EXPIRATION ==========")
            # print(f"Updated Create Date     : {current_create_date}")
            print(f"Updated Expiration Date : {new_expiration_date}")
        else:
            print("-> [WARNING] No database expiration date is configured in ir.config_parameter!")

        print("===========================================================\n")
        return True



    # @api.model
    # def check_database_expiration(self):
    #     """
    #     Cron action to check database expiration date & reason from ir.config_parameter.
    #     If expiration_date exists, add 1 year to it and update database.expiration_date.
    #     """
    #     from dateutil.relativedelta import relativedelta

    #     IrParamSudo = self.env['ir.config_parameter'].sudo()
    #     current_datetime = fields.Datetime.now()
    #     new_expiration_datetime = current_datetime + relativedelta(years=1)
    #     current_create_date = fields.Datetime.to_string(current_datetime)


    #     expiration_date = IrParamSudo.get_param('database.expiration_date')
    #     expiration_reason = IrParamSudo.get_param('database.expiration_reason')
    #     print("================================================\n")
    #     print("\n================ CHECK DATABASE EXPIRATION ================")
    #     print(f"Current Expiration Date   : {expiration_date}")
    #     print(f"Current Expiration Reason : {expiration_reason}")

    #     if expiration_date:
    #         # curr_date_obj = fields.Datetime.to_datetime(expiration_date)
    #         # new_date_obj = curr_date_obj + relativedelta(years=1)
    #         new_expiration_date = fields.Datetime.to_string(new_expiration_datetime)
    #         IrParamSudo.set_param('database.create_date', current_create_date)
    #         IrParamSudo.set_param('database.expiration_date', new_expiration_date)

    #         print(f"-> [UPDATED] Expiration date extended by 1 year: '{expiration_date}' -> '{new_expiration_date}'")
    #         print("\n========== CHECK DATABASE EXPIRATION ==========")
    #         print(f"Updated Create Date     : {current_create_date}")
    #         print(f"Updated Expiration Date : {new_expiration_date}")
    #     else:
    #         print("-> [WARNING] No database expiration date is configured in ir.config_parameter!")

    #     print("===========================================================\n")
    #     return True

