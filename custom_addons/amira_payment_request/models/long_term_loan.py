# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class LongTermLoan(models.Model):
    _name = "long.term.loan"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    # _inherit = ['mail.thread.cc',
    #             'mail.thread.blacklist',
    #             'mail.thread.phone',
    #             'mail.activity.mixin',
    #             'utm.mixin',
    #             'format.address.mixin',
    #             'mail.tracking.duration.mixin',
    #            ]
    name = fields.Char()
    bank_id = fields.Many2one('account.journal', domain=[('type', '=', 'bank')])
    amount = fields.Float()
    currency_id = fields.Many2one('res.currency')
    amount_in_company_currency = fields.Float(compute='get_currency_amount')
    issuance_date = fields.Date()
    due_date = fields.Date()
    bank_account_number = fields.Integer(string='Bank Account No')
    bank_loan_account = fields.Many2one('account.account', string='Bank Loan Acc', domain=[('loan', '=', True)])
    type = fields.Many2one('conf.types')
    purpose = fields.Text()
    description = fields.Text()

    state = fields.Selection([('draft', 'Draft'),
                              ('settle', 'Settle'),
                              ('close', 'Closed')], default='draft')
    move_count = fields.Float(compute='get_move_count')

    @api.onchange('bank_id')
    def get_currency(self):
        for rec in self:
            rec.currency_id = rec.bank_id.currency_id.id

    def get_move_count(self):
        for rec in self:
            rec.move_count = rec.env['account.move'].search_count([('long_term_loan', '=', self.id)])

    def action_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'settle'
                rec.env['account.facility'].create({
                    'name': rec.name,
                    'bank_id': rec.bank_id.id,
                    'amount': rec.amount,
                    'currency_id': rec.currency_id.id,
                    'company_currency': rec.amount_in_company_currency,
                    'type': rec.type.id,
                    'due_date': rec.due_date,
                    'bank_account_number': rec.bank_account_number,
                    'bank_loan_account': rec.bank_loan_account.id,
                    'purpose': rec.purpose,
                    'description': rec.description,

                })

    def create_entry(self):

        return {
            'name': "Entry",
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_model': 'account.move',
            'context': {
                'default_long_term_loan': self.id,
                'default_long_term_loan_amount': self.amount,
                'default_payment_type_id': self.env.ref('amira_payment_request.long_term_loan_payment_type').id
            },
            'view_mode': 'form',

        }

    def button_open_entries(self):
        return {
            'name': "Entries",
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'context': {'create': False},
            'view_mode': 'list,form',
            'domain': [('long_term_loan', '=', self.id)]
        }

    @api.depends('amount', 'currency_id')
    def get_currency_amount(self):
        self.amount_in_company_currency = 0.0
        for rec in self:
            rate_obj = self.env['res.currency.rate'].search([('currency_id', '=', rec.currency_id.id)],
                                                            order='name desc', limit=1).inverse_company_rate
            if rate_obj:
                rec.amount_in_company_currency = rate_obj * rec.amount
            else:
                rec.amount_in_company_currency = rec.amount

    @api.model
    def default_get(self, fields):
        res = super(LongTermLoan, self).default_get(fields)
        res['type'] = self.env.ref('amira_payment_request.long_term_loan_conf').id
        return res

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('long.term.loan')
        return super(LongTermLoan, self).create(vals)
