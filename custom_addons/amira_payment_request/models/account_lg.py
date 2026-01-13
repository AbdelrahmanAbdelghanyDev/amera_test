from odoo import fields, models, api, _
import re


class AccountLG(models.Model):
    _name = 'account.lg'

    state = fields.Selection([
        ('draft', 'Draft'),
        ('open', 'Open'),
        ('close', 'closed'),
    ], default='draft')
    name = fields.Char(readonly=True)

    number = fields.Char(string='LG No')

    bank_id = fields.Many2one('account.journal', string='Bank', domain=[('type', '=', 'bank')])

    amount = fields.Monetary(default=0.0)

    currency_id = fields.Many2one('res.currency')

    company_currency = fields.Float(string='Amount in Company Currency', compute='get_currency_amount')

    issuance_date = fields.Date()

    project_id = fields.Many2one('account.analytic.account')

    customer_id = fields.Many2one('res.partner', domain=[('customer_rank', '>', 0)])

    end_date = fields.Date()

    refund_date = fields.Date()

    cover_percentage_amount = fields.Selection([
        ('percent', 'Percentage'),
        ('amount', 'Amount')
    ], 'Cover Percentage/Amount')

    cover_percentage_amount_number = fields.Integer()

    cover_amount = fields.Monetary(string='Cover Amount', compute='get_cover_amount')

    cover_amount_company = fields.Monetary(compute='get_cover_amount')

    type = fields.Many2one('conf.types', default=lambda self: self.env.ref('amira_payment_request.lg_conf'),
                           readonly=True)

    facility_amount = fields.Float(compute='get_facility_amount')

    extend_date = fields.Date(string='Extend Date')

    purpose = fields.Text()

    note = fields.Text()

    account_type_id = fields.Many2one('payment.request.conf')
    account_type_ids = fields.Many2many('payment.request.conf', compute='_get_types')

    move_count = fields.Integer(compute="_compute_move_count")

    total_closed = fields.Float(string="Total Closed Percentage", readonly=True, copy=False,
                                force_save=True, default=0.0)

    def _compute_move_count(self):
        for rec in self:
            rec.move_count = self.env['account.move'].search_count(
                [('lg_request_id', '=', self.id)])

    def button_open_journal_entries(self):
        return {
            'name': "Journal Entry",
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'context': {'create': False},
            'view_mode': 'list,form',
            'domain': [('lg_request_id', '=', self.id)]
        }

    @api.depends('account_type_id')
    def _get_types(self):
        for rec in self:
            rec.account_type_ids = False
            types_name = []
            type_ids = []
            payment_types = rec.env['payment.request.conf'].search(
                [('name', 'in', ('initial', 'payment', 'final', 'retention')), ('payment_type.name', '=', 'LG')])
            if payment_types:
                for data_type in payment_types:
                    if data_type.name not in types_name:
                        types_name.append(data_type.name)
                        type_ids.append(data_type.id)
                rec.account_type_ids = type_ids

    def action_start(self):
        move_line = []
        for rec in self:
            rec.state = 'open'
            rec.env['account.facility'].create({
                'name': rec.name,
                'number': rec.number,
                'bank_id': rec.bank_id.id,
                'amount': rec.amount,
                'currency_id': rec.currency_id.id,
                'company_currency': rec.company_currency,
                'issuance_date': rec.issuance_date,
                'type': rec.type.id,
                'end_date': rec.end_date,
                'refund_date': rec.refund_date,
                'extend_date': rec.extend_date,
                'partner_id': rec.customer_id.id,
                'project_id': rec.project_id.id,
                'cover_percentage_amount': rec.cover_percentage_amount,
                'cover_percentage_amount_number': rec.cover_percentage_amount_number,
                'facility_amount': rec.facility_amount,
                'purpose': rec.purpose,
                'account_type': rec.account_type_id.name,

            })

            get_configuration_data = self.env['lg.configuration'].search([('type', '=', rec.account_type_id.name)])
            get_journal_with_flag_lg = self.env['account.journal'].search([('lg', '=', True),('name','=',rec.bank_id.name)])
            if get_journal_with_flag_lg:
                if get_configuration_data:
                    move_line.append((0, 0, {
                        'account_id': get_configuration_data.lg_account_id.id,
                        'partner_id': rec.customer_id.id,
                        'name': "Start LG Number / " + str(rec.number),
                        'amount_currency': rec.amount,
                        'currency_id': rec.currency_id.id,
                        'debit': rec.company_currency,
                        'credit': 0.0,
                    }))

                    move_line.append((0, 0, {
                        'account_id': get_configuration_data.lg_bank_account_id.id,
                        'partner_id': rec.customer_id.id,
                        'name': "Start LG Number / " + str(rec.number),
                        'amount_currency': - rec.amount,
                        'currency_id': rec.currency_id.id,
                        'debit': 0.0,
                        'credit': rec.company_currency,
                    }))

                    move_line.append((0, 0, {
                        'account_id': get_configuration_data.covering_account_id.id,
                        'partner_id': rec.customer_id.id,
                        'name': "Start LG Number / " + str(rec.number),
                        'amount_currency': - rec.cover_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': 0.0,
                        'credit': rec.cover_amount_company,
                    }))

                    move_line.append((0, 0, {
                        'account_id': rec.bank_id.default_account_id.id,
                        'partner_id': rec.customer_id.id,
                        'name': "Start LG Number / " + str(rec.number),
                        'amount_currency': rec.cover_amount,
                        'currency_id': rec.currency_id.id,
                        'debit': rec.cover_amount_company,
                        'credit': 0.0,
                    }))
                    self.env['account.move'].create({
                        'date': fields.Date.to_string(fields.Datetime.now()),
                        'journal_id': get_journal_with_flag_lg.id,
                        'line_ids': move_line,
                        'lg_request_id': self.id,
                        'payment_type_id': rec.env.ref('amira_payment_request.lg').id,
                    })

    def action_end(self):
        for rec in self:
            return {
                'name': _('LG Closing'),
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'lg.closing',
                'target': 'new',
                'context': {
                    'default_lg_id': rec.id,
                }
            }

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('account.lg')
        return super(AccountLG, self).create(vals)

    @api.onchange('cover_percentage_amount_number', 'cover_percentage_amount', 'currency_id')
    def get_cover_amount(self):
        self.cover_amount = 0.0
        for rec in self:
            rate_obj = self.env['res.currency.rate'].search([('currency_id', '=', rec.currency_id.id)],
                                                            order='name desc',
                                                            limit=1).inverse_company_rate
            if rec.cover_percentage_amount == 'amount':
                rec.cover_amount = rec.cover_percentage_amount_number
                if rate_obj:
                    rec.cover_amount_company = rate_obj * rec.cover_percentage_amount_number
                else:
                    rec.cover_amount_company = rec.cover_percentage_amount_number
            elif rec.cover_percentage_amount == 'percent':
                rec.cover_amount = (rec.cover_percentage_amount_number * rec.amount) / 100
                if rate_obj:
                    rec.cover_amount_company = rate_obj * (rec.cover_percentage_amount_number * rec.amount) / 100
                else:
                    rec.cover_amount_company = (rec.cover_percentage_amount_number * rec.amount) / 100

    @api.onchange('company_currency', 'currency_id')
    def get_currency_amount(self):
        self.company_currency = 0.0
        for rec in self:
            rate_obj = self.env['res.currency.rate'].search([('currency_id', '=', rec.currency_id.id)],
                                                            order='name desc',
                                                            limit=1).inverse_company_rate
            if rate_obj:
                rec.company_currency = rate_obj * rec.amount
            else:
                rec.company_currency = rec.amount

    @api.onchange('amount')
    def get_facility_amount(self):
        for rec in self:
            rec.facility_amount = rec.amount
