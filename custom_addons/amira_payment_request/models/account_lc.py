from odoo import fields, models, api


class AccountLC(models.Model):
    _name = 'account.lc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    state = fields.Selection([
        ('new', 'New'),
        ('acceptance', 'Acceptance'),
        ('benificiary_settle', 'Benificiary Settle'),
        ('bank_settle', 'Bank Settle'),
    ], default='new')
    name = fields.Char(readonly=True)
    bank_id = fields.Many2one('account.journal', string='Bank', domain=[('type', '=', 'bank')])
    amount = fields.Monetary(default=0.0)
    invoice_amount = fields.Monetary(default=0.0, string="Invoice Amount Currency")
    invoice_company_amount = fields.Float(string='Invoice Amount in Company Currency', compute='get_currency_amount')
    currency_id = fields.Many2one('res.currency')
    company_currency = fields.Float(string='Amount in Company Currency', compute='get_currency_amount')
    project_id = fields.Many2one('account.analytic.account')
    vendor_id = fields.Many2one('res.partner', domain=[('supplier_rank', '>', 0)], string='Beneficiary')
    issuance_date = fields.Date()
    expiry_date = fields.Date()
    awb_bol_date = fields.Date(string='AWB / BOL Date')
    type = fields.Many2one('conf.types', default=lambda self: self.env.ref('amira_payment_request.lc_conf'),
                           readonly=True)
    lc_payment_term = fields.Many2one('account.payment.term', string='LC Payment Term')
    bank_payment_term = fields.Many2one('account.payment.term', string='Bank Payment Term')
    purpose = fields.Text()
    move_count = fields.Integer(compute="_compute_move_count")
    vendor_bill = fields.Many2one('account.move')

    def _compute_move_count(self):
        for rec in self:
            rec.move_count = self.env['account.move'].search_count(
                [('lc_request_id', '=', self.id)])

    def button_open_journal_entries(self):
        return {
            'name': "Journal Entry",
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'context': {'create': False},
            'view_mode': 'list,form',
            'domain': [('lc_request_id', '=', self.id)]
        }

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
                        'payment_type': rec.env.ref('amira_payment_request.lc').id,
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
                        'payment_type': rec.env.ref('amira_payment_request.lc').id,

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
                        'payment_type': rec.env.ref('amira_payment_request.lc').id,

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
                        'payment_type': rec.env.ref('amira_payment_request.lc').id,

                    })

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('account.lc')
        return super(AccountLC, self).create(vals)

    @api.onchange('amount', 'invoice_amount','currency_id')
    def get_currency_amount(self):
        self.company_currency = 0.0
        self.invoice_company_amount = 0.0
        for rec in self:
            rate_obj = self.env['res.currency.rate'].search([('currency_id', '=', rec.currency_id.id)],
                                                            order='name desc', limit=1).inverse_company_rate
            if rate_obj:
                rec.company_currency = rate_obj * rec.amount
                rec.invoice_company_amount = rate_obj * rec.invoice_amount
            else:
                rec.company_currency = rec.amount
                rec.invoice_company_amount = rec.invoice_amount