from odoo import fields, models, api


class AccountLC(models.Model):
    _inherit = 'account.lc'
    def action_accept(self):
        move_line = []
        for rec in self:
            rec.state = 'acceptance'
            rec.env['account.facility'].create({
                'name': rec.name,
                'bank_id': rec.bank_id.id,
                'amount': rec.amount,
                'currency_id': rec.currency_id.id,
                'company_currency': rec.company_currency,
                'issuance_date': rec.issuance_date,
                'lc_payment_term': rec.lc_payment_term.id,
                'bank_payment_term': rec.bank_payment_term.id,
                'type': rec.type.id,
                'awb_bol_date': rec.awb_bol_date,
                'expiry_date': rec.expiry_date,
                'partner_id': rec.vendor_id.id,
                'project_id': rec.project_id.id,
                'invoice_amount': rec.invoice_amount,
                'invoice_company_amount': rec.invoice_company_amount,
            })

            get_configuration_data = self.env['lc.configuration'].search([])
            get_journal_with_flag_lg = self.env['account.journal'].search([('lc', '=', True),('name','=',rec.bank_id.name)])
            if get_configuration_data:
                if get_journal_with_flag_lg:
                    move_line.append((0, 0, {
                        'account_id': rec.vendor_id.property_account_payable_id.id,
                        'partner_id': rec.vendor_id.id,
                        'name': "Acceptance LC",
                        'amount_currency': rec.invoice_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': rec.invoice_company_amount,
                        'credit': 0.0,
                    }))

                    move_line.append((0, 0, {
                        'account_id': get_configuration_data.lc_acceptances_id.id,
                        'partner_id': rec.vendor_id.id,
                        'name': "Acceptance LC ",
                        'amount_currency': - rec.invoice_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': 0.0,
                        'credit': rec.invoice_company_amount,

                    }))

                    self.env['account.move'].create({
                        'state': 'draft',
                        'date': fields.Date.to_string(fields.Datetime.now()),
                        'journal_id': get_journal_with_flag_lg.id,
                        'line_ids': move_line,
                        'lc_request_id': self.id,
                        'payment_type_id': rec.env.ref('shehabco_payment_request.lc').id
                    })

    def action_benificiary(self):
        for rec in self:
            rec.state = 'benificiary_settle'
            move_line = []
            get_configuration_data = self.env['lc.configuration'].search([])
            get_journal_with_flag_lg = self.env['account.journal'].search([('lc', '=', True),('name','=',rec.bank_id.name)])
            if get_configuration_data:
                if get_journal_with_flag_lg:
                    move_line.append((0, 0, {
                        'account_id': get_configuration_data.lc_acceptances_id.id,
                        'partner_id': rec.vendor_id.id,
                        'name': "Bank Pay",
                        'amount_currency': rec.invoice_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': rec.invoice_company_amount,
                        'credit': 0.0,
                    }))

                    move_line.append((0, 0, {
                        'account_id': get_configuration_data.lc_trust_receipts_id.id,
                        'partner_id': rec.vendor_id.id,
                        'name': "Bank Pay ",
                        'amount_currency': - rec.invoice_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': 0.0,
                        'credit': rec.invoice_company_amount,
                    }))

                    self.env['account.move'].create({
                        'state': 'draft',
                        'date': fields.Date.to_string(fields.Datetime.now()),
                        'journal_id': get_journal_with_flag_lg.id,
                        'line_ids': move_line,
                        'lc_request_id': self.id,
                        'payment_type_id': rec.env.ref('shehabco_payment_request.lc').id,

                    })

    def action_bank(self):
        for rec in self:
            rec.state = 'bank_settle'
            move_line = []
            get_configuration_data = self.env['lc.configuration'].search([])
            get_journal_with_flag_lg = self.env['account.journal'].search([('lc', '=', True),('name','=',rec.bank_id.name)])
            if get_configuration_data:
                if get_journal_with_flag_lg:
                    move_line.append((0, 0, {
                        'account_id': get_configuration_data.lc_acceptances_id.id,
                        'partner_id': rec.vendor_id.id,
                        'name': "Bank Pay",
                        'amount_currency': rec.invoice_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': rec.invoice_company_amount,
                        'credit': 0.0,
                    }))

                    move_line.append((0, 0, {
                        'account_id': rec.bank_id.default_account_id.id,
                        'partner_id': rec.vendor_id.id,
                        'name': "Bank Pay ",
                        'amount_currency': - rec.invoice_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': 0.0,
                        'credit': rec.invoice_company_amount,
                    }))

                    self.env['account.move'].create({
                        'state': 'draft',
                        'date': fields.Date.to_string(fields.Datetime.now()),
                        'journal_id': rec.bank_id.id,
                        'line_ids': move_line,
                        'lc_request_id': self.id,
                        'payment_type_id': rec.env.ref('shehabco_payment_request.lc').id,

                    })
    def action_bank_settle(self):
        for rec in self:
            rec.state = 'bank_settle'
            move_line = []
            get_configuration_data = self.env['lc.configuration'].search([])
            get_journal_with_flag_lg = self.env['account.journal'].search([('lc', '=', True),('name','=',rec.bank_id.name)])
            if get_configuration_data:
                if get_journal_with_flag_lg:
                    move_line.append((0, 0, {
                        'account_id': get_configuration_data.lc_trust_receipts_id.id,
                        'partner_id': rec.vendor_id.id,
                        'name': "Bank Settle",
                        'amount_currency': rec.invoice_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': rec.invoice_company_amount,
                        'credit': 0.0,
                    }))

                    move_line.append((0, 0, {
                        'account_id': rec.bank_id.default_account_id.id,
                        'partner_id': rec.vendor_id.id,
                        'name': "Bank Settle",
                        'amount_currency': - rec.invoice_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': 0.0,
                        'credit': rec.invoice_company_amount,
                    }))

                    self.env['account.move'].create({
                        'state': 'draft',
                        'date': fields.Date.to_string(fields.Datetime.now()),
                        'journal_id': rec.bank_id.id,
                        'line_ids': move_line,
                        'lc_request_id': self.id,
                        'payment_type_id': rec.env.ref('shehabco_payment_request.lc').id

                    })

class AccountMove(models.Model):
    _inherit = "account.move"

    payment_type_id = fields.Many2one('payment.type')
