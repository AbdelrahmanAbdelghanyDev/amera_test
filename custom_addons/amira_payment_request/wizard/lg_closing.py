from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date


class LgClosing(models.TransientModel):
    _name = "lg.closing"

    lg_id = fields.Many2one(comodel_name="account.lg", string="LG#")
    closing_percentage = fields.Float(string="Closing %", required=True)


    def lg_closing_action(self):
        lg_id = self.lg_id
        move_line = []
        if lg_id.total_closed + self.closing_percentage > 100:
            raise ValidationError(_('Total closed Can not Exceed 100 , it is %s now.') % str(lg_id.total_closed))

        get_configuration_data = self.env['lg.configuration'].search([('type', '=', lg_id.account_type_id.name)])
        get_journal_with_flag_lg = self.env['account.journal'].search([('lg', '=', True)])
        if get_journal_with_flag_lg:
            if get_configuration_data:
                move_line.append((0, 0, {
                    'account_id': get_configuration_data.lg_account_id.id,
                    'partner_id': lg_id.customer_id.id,
                    'name': "Close LG Number / " + str(lg_id.number),
                    'amount_currency': - lg_id.amount * self.closing_percentage / 100,
                    'currency_id': lg_id.currency_id.id,
                    'debit': 0.0,
                    'credit': lg_id.company_currency * self.closing_percentage / 100,
                }))

                move_line.append((0, 0, {
                    'account_id': get_configuration_data.lg_bank_account_id.id,
                    'partner_id': lg_id.customer_id.id,
                    'name': "Close LG Number / " + str(lg_id.number),
                    'amount_currency': lg_id.amount * self.closing_percentage / 100,
                    'currency_id': lg_id.currency_id.id,
                    'debit': lg_id.company_currency * self.closing_percentage / 100,
                    'credit': 0.0,
                }))

                move_line.append((0, 0, {
                    'account_id': get_configuration_data.covering_account_id.id,
                    'partner_id': lg_id.customer_id.id,
                    'name': "Close LG Number / " + str(lg_id.number),
                    'amount_currency': lg_id.cover_amount * self.closing_percentage / 100,
                    'currency_id': lg_id.currency_id.id,
                    'debit': lg_id.cover_amount_company * self.closing_percentage / 100,
                    'credit': 0.0,
                }))

                move_line.append((0, 0, {
                    'account_id': lg_id.bank_id.default_account_id.id,
                    'partner_id': lg_id.customer_id.id,
                    'name': "Close LG Number / " + str(lg_id.number),
                    'amount_currency': - lg_id.cover_amount * self.closing_percentage / 100,
                    'currency_id': lg_id.currency_id.id,
                    'debit': 0.0,
                    'credit': lg_id.cover_amount_company * self.closing_percentage / 100,
                }))

                self.env['account.move'].create({
                    'date': fields.Date.to_string(fields.Datetime.now()),
                    'journal_id': lg_id.bank_id.id,
                    'line_ids': move_line,
                    'lg_request_id': lg_id.id,
                    'payment_type_id': self.env.ref('amira_payment_request.lg').id,

                })
                lg_id.total_closed += self.closing_percentage
                if lg_id.total_closed == 100:
                    lg_id.state = 'close'
