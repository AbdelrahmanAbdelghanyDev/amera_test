# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class PaymentRequest(models.Model):
    _name = "payment.request"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    created_by_id = fields.Many2one('res.users', default=lambda self: self.env.user.id)
    approved_by_id = fields.Many2one('res.users')
    approved_date = fields.Datetime(string='Date')
    date = fields.Date(default=lambda self: fields.Date.today())
    reason_id = fields.Many2one('payment.request.reason')
    amount = fields.Float()
    currency_id = fields.Many2one('res.currency')
    description = fields.Text()
    state = fields.Selection([
        ('draft', 'Draft'),
        ('head_of_department', 'Head Of Department'),
        ('ceo', 'CEO'),
        ('hr', 'HR'),
        ('finance_approve', 'Finance Approve'),
        ('done', 'Done'),
        ('close', 'closed')

    ], default='draft')
    company_amount = fields.Float(string='Invoice Amount in Company Currency', compute='get_currency_amount')
    refuse_comment = fields.Char(string="Reject Reason")

    # @api.onchange('journal_id')
    # def get_currency(self):
    #     for rec in self:
    #         rec.currency_id = rec.journal_id.currency_id.id

    def do_refuse(self):
        return {
            'name': "Reject",
            'type': 'ir.actions.act_window',
            'res_model': 'reject.wizard',
            'view_mode': 'form',
            'target': 'new'

        }

    @api.onchange('amount', 'currency_id')
    def get_currency_amount(self):
        self.company_amount = 0.0
        for rec in self:
            rate_obj = self.env['res.currency.rate'].search([('currency_id', '=', rec.currency_id.id)],
                                                            order='name desc',
                                                            limit=1).inverse_company_rate
            if rate_obj:
                rec.company_amount = rate_obj * rec.amount
            else:
                rec.company_amount = rec.amount

    type = fields.Many2one('payment.request.conf')

    account_type_ids = fields.Many2many('payment.request.conf', compute='_get_types')

    @api.depends('type')
    def _get_types(self):
        for rec in self:
            # rec.type_ids = False
            rec.account_type_ids = False
            types_name = []
            type_ids = []
            payment_types = rec.env['payment.request.conf'].search(
                ['|', '|',
                 ('type_name', '=', 'Bank'), ('type_name', '=', 'Cash'),
                 ('type_name', '=', 'Check Request')])
            if payment_types:
                for data_type in payment_types:
                    if data_type.type_name not in types_name:
                        types_name.append(data_type.type_name)
                        type_ids.append(data_type.id)

                rec.account_type_ids = type_ids

                # current_user = fields.Many2one('res.users',compute='get_current_user')
    # def get_current_user(self):
    #     for rec in self:
    #         rec.current_user = rec.env.user.id
    payment_type_ids = fields.One2many('payment.type', 'payment_request_id', compute='_get_payment_types')
    account_ids = fields.Many2many('account.account', compute='_get_accounts')
    journal_ids = fields.Many2many('account.journal', compute='_get_journals')

    history_approval = fields.One2many('history.approval', 'payment_request_id')
    approve_to_run = fields.One2many('approve.to.run', 'payment_request_id')
    history_reject = fields.One2many('history.reject', 'payment_request_id')

    @api.depends('type')
    def _get_journals(self):
        for rec in self:
            if rec.type.type_name == 'Bank':
                journals = rec.env['account.journal'].search([('type', '=', 'bank')])
                rec.journal_ids = journals
            elif rec.type.type_name == 'Cash':
                journals = rec.env['account.journal'].search([('type', '=', 'cash')])
                rec.journal_ids = journals
            elif rec.type.type_name == 'Check Request':
                journals = rec.env['account.journal'].search([('type', 'in', ('cash', 'bank'))])
                rec.journal_ids = journals

            else:
                rec.journal_ids = False

    @api.depends('payment_type_name')
    def _get_accounts(self):
        for rec in self:

            # if rec.payment_type_name == 'Facility Payment':
            #     accounts = rec.env['account.account'].search([('facility','=',True)])
            #     rec.account_ids = accounts
            # elif rec.payment_type_name == 'Related Company Transfer':
            #     accounts = rec.env['account.account'].search([('related_company_transfer','=',True)])
            #     rec.account_ids = accounts
            # elif rec.payment_type_name == 'Third Party Partner':
            #     accounts = rec.env['account.account'].search([('third_party_partner','=',True)])
            #     rec.account_ids = accounts
            #
            # elif rec.payment_type_name == 'Fixed Assets':
            #     accounts = rec.env['account.account'].search([('fixed_assets','=',True)])
            #     rec.account_ids = accounts
            # elif rec.payment_type_name == 'Funding For Company Safe':
            #     accounts = rec.env['account.account'].search([('funding_for_company_safe','=',True)])
            #     rec.account_ids = accounts
            if rec.payment_type_name == 'Partner Transfer':
                accounts = rec.env['account.account'].search([('partner_transfer', '=', True)])
                rec.account_ids = accounts
            elif rec.payment_type_name == 'Loan':
                accounts = rec.env['account.account'].search([('loan', '=', True)])
                rec.account_ids = accounts
            elif rec.payment_type_name == 'Expenses':
                accounts = rec.env['account.account'].search([('expenses', '=', True)])
                rec.account_ids = accounts
            elif rec.payment_type_name == 'Petty Cash':
                accounts = rec.env['account.account'].search([('petty_cash', '=', True)])
                rec.account_ids = accounts
            else:
                rec.account_ids = False

    @api.depends('type')
    def _get_payment_types(self):
        for rec in self:
            types_bank = []
            types_cash = []
            types_check_request = []
            if rec.type.type_name == 'Bank':
                payment_types = rec.env['payment.request.conf'].search([('type_name', '=', 'Bank')])
                if payment_types:
                    for data_type in payment_types:
                        if data_type.payment_type.id:
                            if data_type.payment_type.id not in types_bank:
                                types_bank.append(data_type.payment_type.id)
                    rec.payment_type_ids = types_bank
                else:
                    rec.payment_type_ids = False
            elif rec.type.type_name == 'Cash':
                payment_types = rec.env['payment.request.conf'].search([('type_name', '=', 'Cash')])
                if payment_types:
                    for data_type in payment_types:
                        if data_type.payment_type.id:
                            if data_type.payment_type.id not in types_cash:
                                types_cash.append(data_type.payment_type.id)
                    rec.payment_type_ids = types_cash
                else:
                    rec.payment_type_ids = False
            elif rec.type.type_name == 'Check Request':
                payment_types = rec.env['payment.request.conf'].search([('type_name', '=', 'Check Request')])
                if payment_types:
                    for data_type in payment_types:
                        if data_type.payment_type.id:
                            if data_type.payment_type.id not in types_check_request:
                                types_check_request.append(data_type.payment_type.id)
                    rec.payment_type_ids = types_check_request
                else:
                    rec.payment_type_ids = False
            else:
                rec.payment_type_ids = False

    payment_type = fields.Many2one('payment.type')
    payment_type_name = fields.Char(related='payment_type.name')
    journal_id = fields.Many2one('account.journal', string='Journal', domain=[('type', '=', 'bank')])
    destination_journal_id = fields.Many2one('account.journal',
                                             domain=[('type', 'in', ('bank', 'cash'))])
    partner_id = fields.Many2one('res.partner')
    internal_transfer = fields.Boolean(default=True)
    payment_count = fields.Integer(compute="_compute_payment_count")
    account_id = fields.Many2one('account.account')

    @api.constrains('amount')
    def check_amount(self):
        for rec in self:
            if rec.amount <= 0:
                raise ValidationError('Please insert valid amount !')

    def _compute_payment_count(self):
        for rec in self:
            rec.payment_count = self.env['account.payment'].search_count(
                [('payment_request_id', '=', self.id)])

    move_count = fields.Integer(compute="_compute_move_count")

    def _compute_move_count(self):
        for rec in self:
            rec.move_count = self.env['account.move'].search_count(
                [('payment_request_id', '=', self.id)])

    @api.onchange('type')
    def clear_fields(self):
        self.partner_id = False
        self.journal_id = False

    # def action_done(self):
    #     for rec in self:
    #         rec.state = 'finance_Approve'
    def create_entry_and_payment(self):
        for rec in self:
            # if rec.payment_type.id == rec.env.ref('amira_payment_request.issuing_checks').id:
            #
            #     rec.env['account.payment'].create({
            #         'state': 'draft',
            #         'payment_type': 'outbound',
            #         'partner_id': rec.partner_id.id,
            #         'amount': rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'date': rec.date,
            #         # 'payment_method_line_id': self.env.ref('account_check_printing.account_payment_method_check').id,
            #         'payment_method_line_id': self.env.ref('triosoftchecks_v2.account_payment_method_batch_out').id,
            #         'show_partner_bank_account': False,
            #         'journal_id': rec.journal_id.id,
            #         'ref': rec.description,
            #         'payment_request_id': self.id,
            #         'payment_entry_type_id': self.env.ref('amira_payment_request.issuing_checks').id
            #
            #     })
            #
            #     # payment.journal_id.payment_request_id = rec.id
            #     # payment.journal_id._compute_inbound_payment_method_line_ids()
            #     # print(payment.journal_id.payment_request_id.amount,'aaaaaaaaa')
            # elif rec.payment_type.id == rec.env.ref('amira_payment_request.vendor_payment').id:
            #
            #     rec.env['account.payment'].create({
            #         'partner_type': 'supplier',
            #         'state': 'draft',
            #         'payment_type': 'outbound',
            #         'partner_id': rec.partner_id.id,
            #         'amount': rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'date': rec.date,
            #         'journal_id': rec.journal_id.id,
            #         'ref': rec.description,
            #         'payment_request_id': self.id,
            #         'payment_entry_type_id': self.env.ref('shehabco_payment_request.vendor_payment').id
            #     })
            # elif rec.payment_type_name == 'Facility Payment':
            #     move_line = []
            #     move_line.append((0, 0, {
            #         'account_id': rec.account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': rec.company_amount,
            #         'credit': 0.0,
            #
            #     }))
            #     move_line.append((0, 0, {
            #         'account_id': rec.journal_id.default_account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': - rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': 0.0,
            #         'credit': rec.company_amount,
            #
            #     }))
            #
            #     rec.env['account.move'].create({
            #         'state': 'draft',
            #         'date': rec.date,
            #         'journal_id': rec.journal_id.id,
            #         'line_ids': move_line,
            #         'payment_request_id':self.id,
            #         'payment_type': rec.payment_type.id,
            #
            #     })
            # elif rec.payment_type_name == 'Third Party Partner':
            #
            #     move_line = []
            #     move_line.append((0, 0, {
            #         'account_id': rec.account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': rec.company_amount,
            #         'credit': 0.0,
            #
            #     }))
            #     move_line.append((0, 0, {
            #         'account_id': rec.journal_id.default_account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': - rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': 0.0,
            #         'credit': rec.company_amount,
            #
            #     }))
            #
            #     rec.env['account.move'].create({
            #         'state': 'draft',
            #         'date': rec.date,
            #         'journal_id': rec.journal_id.id,
            #         'line_ids': move_line,
            #         'payment_request_id':self.id,
            #         'payment_type': rec.payment_type.id,
            #
            #     })
            # elif rec.payment_type_name == 'Fixed Assets':
            #     move_line = []
            #     move_line.append((0, 0, {
            #         'account_id': rec.account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': rec.company_amount,
            #         'credit': 0.0,
            #
            #     }))
            #     move_line.append((0, 0, {
            #         'account_id': rec.journal_id.default_account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': - rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': 0.0,
            #         'credit': rec.company_amount,
            #
            #     }))
            #
            #     rec.env['account.move'].create({
            #         'state': 'draft',
            #         'date': rec.date,
            #         'journal_id': rec.journal_id.id,
            #         'line_ids': move_line,
            #         'payment_request_id':self.id,
            #         'payment_type': rec.payment_type.id,
            #
            #     })
            # elif rec.payment_type_name == "Funding For Company Safe":
            #     move_line = []
            #     move_line.append((0, 0, {
            #         'account_id': rec.account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': rec.company_amount,
            #         'credit': 0.0,
            #
            #     }))
            #     move_line.append((0, 0, {
            #         'account_id': rec.journal_id.default_account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': - rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': 0.0,
            #         'credit': rec.company_amount,
            #
            #     }))
            #
            #     rec.env['account.move'].create({
            #         'state': 'draft',
            #         'date': rec.date,
            #         'journal_id': rec.journal_id.id,
            #         'line_ids': move_line,
            #         'payment_request_id': self.id,
            #         'payment_type': rec.payment_type.id,
            #
            #     })
            # elif rec.payment_type.id == rec.env.ref('shehabco_payment_request.internal_transfer').id:
            #
            #     rec.env['account.payment'].create({
            #         'state': 'draft',
            #         'is_internal_transfer': True,
            #         'destination_journal_id': rec.destination_journal_id.id,
            #         'payment_type': 'outbound',
            #         'amount': rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'date': rec.date,
            #         'journal_id': rec.journal_id.id,
            #         'ref': rec.description,
            #         'payment_request_id': self.id,
            #         'payment_entry_type_id': self.env.ref('shehabco_payment_request.internal_transfer').id
            #
            #     })
            if rec.payment_type.id == rec.env.ref('amira_payment_request.partner_transfer').id:
                move_line= []
                move_line.append((0, 0, {
                    'account_id': rec.account_id.id,
                    'partner_id': rec.partner_id.id,
                    'amount_currency': rec.amount,
                    'currency_id': rec.currency_id.id,
                    'debit': rec.company_amount,
                    'credit': 0.0,

                }))
                move_line.append((0, 0, {
                    'account_id': rec.journal_id.default_account_id.id,
                    'partner_id': rec.partner_id.id,
                    'amount_currency': - rec.amount,
                    'currency_id': rec.currency_id.id,
                    'debit': 0.0,
                    'credit': rec.company_amount,

                }))

                account_move = rec.env['account.move'].create({
                    'state': 'draft',
                    'date': rec.date,
                    'journal_id': rec.journal_id.id,
                    'line_ids': move_line,
                    'payment_request_id': self.id,
                    'payment_type_id': rec.payment_type.id,

                })
                account_move.action_post()
            # elif rec.payment_type.id == rec.env.ref('amira_payment_request.related_company_transfer').id:
            #     move_line= []
            #     move_line.append((0, 0, {
            #         'account_id': rec.account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': rec.company_amount,
            #         'credit': 0.0,
            #
            #     }))
            #     move_line.append((0, 0, {
            #         'account_id': rec.journal_id.default_account_id.id,
            #         'partner_id': rec.partner_id.id,
            #         'amount_currency': - rec.amount,
            #         'currency_id': rec.currency_id.id,
            #         'debit': 0.0,
            #         'credit': rec.company_amount,
            #
            #     }))
            #
            #     rec.env['account.move'].create({
            #         'state': 'draft',
            #         'date': rec.date,
            #         'journal_id': rec.journal_id.id,
            #         'line_ids': move_line,
            #         'payment_request_id': self.id,
            #         'payment_type': rec.payment_type.id,
            #
            #     })
            elif rec.payment_type.id == rec.env.ref('amira_payment_request.petty_cash').id:
                move_line = []
                move_line.append((0, 0, {
                    'account_id': rec.account_id.id,
                    'partner_id': rec.partner_id.id,
                    'amount_currency': rec.amount,
                    'currency_id': rec.currency_id.id,
                    'debit': rec.company_amount,
                    'credit': 0.0,

                }))
                move_line.append((0, 0, {
                    'account_id': rec.journal_id.default_account_id.id,
                    'partner_id': rec.partner_id.id,
                    'amount_currency': - rec.amount,
                    'currency_id': rec.currency_id.id,
                    'debit': 0.0,
                    'credit': rec.company_amount,

                }))

                account_move = rec.env['account.move'].create({
                    'state': 'draft',
                    'date': rec.date,
                    'journal_id': rec.journal_id.id,
                    'line_ids': move_line,
                    'payment_request_id': self.id,
                    'payment_type_id': rec.payment_type.id,

                })
                account_move.action_post()

                # rec.env['account.payment'].create({
                #     'partner_type': 'supplier',
                #     'state': 'draft',
                #     'payment_type': 'outbound',
                #     'partner_id': rec.created_by_id.partner_id.id,
                #     'amount': rec.amount,
                #     'currency_id': rec.currency_id.id,
                #     'date': rec.date,
                #     'journal_id': rec.journal_id.id,
                #     'petty_cash': True,
                #
                #     'payment_request_id': self.id,
                #     'payment_entry_type_id': self.env.ref('amira_payment_request.petty_cash').id
                # })
            elif rec.payment_type.id == rec.env.ref('amira_payment_request.loan').id:

                move_line = []
                move_line.append((0, 0, {
                    'account_id': rec.account_id.id,
                    'partner_id': rec.partner_id.id,
                    'amount_currency': rec.amount,
                    'currency_id': rec.currency_id.id,
                    'debit': rec.company_amount,
                    'credit': 0.0,

                }))
                move_line.append((0, 0, {
                    'account_id': rec.journal_id.default_account_id.id,
                    'partner_id': rec.partner_id.id,
                    'amount_currency': - rec.amount,
                    'currency_id': rec.currency_id.id,
                    'debit': 0.0,
                    'credit': rec.company_amount,

                }))

                account_move = rec.env['account.move'].create({
                    'state': 'draft',
                    'date': rec.date,
                    'journal_id': rec.journal_id.id,
                    'line_ids': move_line,
                    'payment_request_id': self.id,
                    'payment_type': rec.payment_type.id,

                })
                account_move.action_post()
            elif rec.payment_type.id == rec.env.ref('amira_payment_request.expenses').id:

                move_line = []
                move_line.append((0, 0, {
                    'account_id': rec.account_id.id,
                    'partner_id': rec.partner_id.id,
                    'amount_currency': rec.amount,
                    'currency_id': rec.currency_id.id,
                    'debit': rec.company_amount,
                    'credit': 0.0,

                }))
                move_line.append((0, 0, {
                    'account_id': rec.journal_id.default_account_id.id,
                    'partner_id': rec.partner_id.id,
                    'amount_currency': - rec.amount,
                    'currency_id': rec.currency_id.id,
                    'debit': 0.0,
                    'credit': rec.company_amount,
                }))

                account_move = rec.env['account.move'].create({
                    'state': 'draft',
                    'date': rec.date,
                    'journal_id': rec.journal_id.id,
                    'line_ids': move_line,
                    'payment_request_id': self.id,
                    'payment_type': rec.payment_type.id,

                })
                account_move.action_post()

    def action_confirm(self):
        for rec in self:
            rec.action_approve()

    def action_create_entry(self):
        return {
            'name': "Journal Entry",
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'context': {'default_payment_request_id': self.id,
                        'default_salaries_amount': self.amount,
                        'default_payment_type': self.env.ref('amira_payment_request.salaries').id},
            'target': 'new',
            'view_mode': 'form',
        }

    def update_history_approval_lines(self, approval_line):
        for rec in self:
            history_approval = []
            history_approval.append((0, 0, {
                'assignee': rec.env.user.id,
                'approve_date': datetime.now(),
                'state': approval_line.stage,
                'sequence': approval_line.sequence,
            }))
            rec.history_approval = history_approval

    def update_history_reject_lines(self):
        for rec in self:
            history_reject = []
            history_reject.append((0, 0, {
                'assignee': rec.env.user.id,
                'reject_date': datetime.now(),
                'state': rec.state,
                'reject_reason': rec.refuse_comment,
            }))
            rec.history_reject = history_reject

    def update_approve_to_run(self):
        for rec in self:
            employee = rec.env['hr.employee'].search([('user_id', '=', rec.env.user.id)], limit=1)
            approve_to_run = []
            # if rec.amount > rec.type.ceo_limit:
            #     users_to_approve = rec.env['approve.cycle'].search(
            #         [('stage', '=', ('head_of_department', 'hr', 'finance_approve')), ('did_approve', '=', False), '|',
            #          ('department_id', '=', False), ('department_id', '=', employee.department_id.id)])
            if rec.payment_type_name in ('Salaries', 'Expenses', 'Loan', 'Petty Cash'):
                users_to_approve = rec.env['approve.cycle'].search(
                    [('stage', 'in', ('head_of_department', 'hr', 'finance_approve')), ('did_approve', '=', False), '|',
                     ('department_id', '=', False), ('department_id', '=', employee.department_id.id)])
            else:
                users_to_approve = rec.env['approve.cycle'].search(
                    [('stage', 'in', ('head_of_department', 'finance_approve')), ('did_approve', '=', False), '|',
                     ('department_id', '=', False), ('department_id', '=', employee.department_id.id)])

            for line in users_to_approve:
                approve_to_run.append((0, 0, {
                    'assignee': line.user_ids.ids,
                    'state': line.stage,
                    'sequence': line.sequence,

                }))
            if rec.amount > rec.type.ceo_limit:
                users_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'ceo'), ('did_approve', '=', False), '|',
                     ('department_id', '=', False), ('department_id', '=', employee.department_id.id)], limit=1)
                approve_to_run.append((0, 0, {
                    'assignee': users_to_approve.user_ids.ids,
                    'state': users_to_approve.stage,
                    'sequence': users_to_approve.sequence,
                }))

            rec.approve_to_run = approve_to_run

    user_ids = fields.Many2many('res.users', compute='update_authorized_users', store=0)
    allowed_user_ids = fields.Many2many('res.users', compute='get_allowed_users', relation='allowed_users',
                                        store=1)
    current_user_id = fields.Many2one('res.users', compute='get_current_user')
    hide_buttons = fields.Boolean()

    def get_current_user(self):
        for rec in self:
            rec.current_user_id = rec.env.user.id

    @api.depends('state')
    def get_allowed_users(self):
        for rec in self:
            employee = rec.env['hr.employee'].search([('user_id', '=', rec.env.user.id)], limit=1)
            if rec.state == 'head_of_department':
                users_already_approved = rec.history_approval.filtered(
                    lambda line: line.state == 'head_of_department').mapped('assignee')
                rec.allowed_user_ids = False
                head_of_department_users_to_approve = rec.env['approve.cycle'].search([
                    ('stage', '=', 'head_of_department'), ('user_ids', 'not in', users_already_approved.ids)
                    , '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)
                ], limit=1, order='sequence asc')
                for line in head_of_department_users_to_approve:
                    rec.allowed_user_ids = line.user_ids

            elif rec.state == 'ceo':
                users_already_approved = rec.history_approval.filtered(
                    lambda line: line.state == 'ceo').mapped('assignee')
                rec.allowed_user_ids = False
                ceo_users_to_approve = rec.env['approve.cycle'].search([
                    ('stage', '=', 'ceo'), ('user_ids', 'not in', users_already_approved.ids)
                    , '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)
                ], limit=1, order='sequence asc')
                for line in ceo_users_to_approve:
                    rec.allowed_user_ids = line.user_ids

            elif rec.state == 'hr':
                users_already_approved = rec.history_approval.filtered(
                    lambda line: line.state == 'hr').mapped('assignee')
                rec.allowed_user_ids = False
                hr_users_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'hr'), ('user_ids', 'not in', users_already_approved.ids),
                     '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)],
                    limit=1, order='sequence asc')
                for line in hr_users_to_approve:
                    rec.allowed_user_ids = line.user_ids

            elif rec.state == 'finance_approve':
                users_already_approved = rec.history_approval.filtered(
                    lambda line: line.state == 'finance_approve').mapped('assignee')
                rec.allowed_user_ids = False
                finance_approve_users_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'finance_approve'), ('user_ids', 'not in', users_already_approved.ids),
                     '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)],
                    limit=1, order='sequence asc')
                for line in finance_approve_users_to_approve:
                    rec.allowed_user_ids = line.user_ids
            else:
                rec.allowed_user_ids = False

    # @api.depends('state')
    def update_authorized_users(self):
        for rec in self:
            employee = rec.env['hr.employee'].search([('user_id', '=', rec.env.user.id)], limit=1)
            # usrs = []
            if rec.state == 'head_of_department':
                users_already_approved = rec.history_approval.filtered(
                    lambda line: line.state == 'head_of_department').mapped('assignee')
                rec.user_ids = False
                head_of_department_users_to_approve = rec.env['approve.cycle'].search([
                    ('stage', '=', 'head_of_department'), ('user_ids', 'not in', users_already_approved.ids)
                    , '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)
                ], limit=1, order='sequence asc')
                for line in head_of_department_users_to_approve:
                    rec.user_ids = line.user_ids
                if self.env.user.id not in rec.user_ids.ids:
                    rec.hide_buttons = True
                else:
                    rec.hide_buttons = False

            elif rec.state == 'ceo':
                users_already_approved = rec.history_approval.filtered(
                    lambda line: line.state == 'ceo').mapped('assignee')
                rec.user_ids = False
                ceo_users_to_approve = rec.env['approve.cycle'].search([
                    ('stage', '=', 'ceo'), ('user_ids', 'not in', users_already_approved.ids)
                    , '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)
                ], limit=1, order='sequence asc')
                for line in ceo_users_to_approve:
                    rec.user_ids = line.user_ids
                if self.env.user.id not in rec.user_ids.ids:
                    rec.hide_buttons = True
                else:
                    rec.hide_buttons = False

            elif rec.state == 'hr':
                users_already_approved = rec.history_approval.filtered(
                    lambda line: line.state == 'hr').mapped('assignee')
                rec.user_ids = False
                hr_users_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'hr'), ('user_ids', 'not in', users_already_approved.ids),
                     '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)]
                    , limit=1, order='sequence asc')
                for line in hr_users_to_approve:
                    # usrs.append(line.user_ids.ids)
                    rec.user_ids = line.user_ids
                if self.env.user.id not in rec.user_ids.ids:
                    rec.hide_buttons = True
                else:
                    rec.hide_buttons = False

            elif rec.state == 'finance_approve':
                users_already_approved = rec.history_approval.filtered(
                    lambda line: line.state == 'finance_approve').mapped('assignee')
                rec.user_ids = False
                finance_approve_users_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'finance_approve'), ('user_ids', 'not in', users_already_approved.ids),'|',('department_id','=',False),('department_id','=',employee.department_id.id)], limit=1, order='sequence asc')
                for line in finance_approve_users_to_approve:
                    # usrs.append(line.user_ids.ids)
                    rec.user_ids = line.user_ids
                if self.env.user.id not in rec.user_ids.ids:
                    rec.hide_buttons = True
                else:
                    rec.hide_buttons = False

            else:
                rec.user_ids = False
                rec.hide_buttons = False

    def action_head_of_department_approve(self):
        for rec in self:
            # users_already_approved = rec.history_approval.filtered(
            # lambda line:line.state =='head_of_department').mapped('assignee')

            employee = rec.env['hr.employee'].search([('user_id', '=', rec.env.user.id)], limit=1)
            user_did_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'head_of_department'), ('user_ids', 'in', rec.env.user.id),
                 '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)], limit=1,
                order='sequence asc')
            # user_did_approve.did_approve = True

            rec.update_history_approval_lines(user_did_approve)
            users_already_approved = rec.history_approval.filtered(
                lambda line: line.state == 'head_of_department').mapped('assignee')

            user_to_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'head_of_department'), ('user_ids', 'not in', users_already_approved.ids),
                 '|', ('department_id', '=', False),
                 ('department_id', '=', employee.department_id.id)], limit=1, order='sequence asc')
            notification_ids = []
            if user_to_approve:
                for user in user_to_approve.user_ids:
                    notification_ids.append((0, 0, {
                        'res_partner_id': user.partner_id.id,
                        'notification_type': 'inbox'
                    }))

                rec.send_notification(notification_ids)
            else:
                #TODO add CEO APPROVAL
                # users_approved = rec.env['approve.cycle'].search(
                #     [('stage', '=', 'head_of_department')])
                # for user in users_approved:
                #     user.did_approve = False

                hr_user_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'hr'), '|', ('department_id', '=', False),
                     ('department_id', '=', employee.department_id.id)], limit=1, order='sequence asc')
                finance_approve_user_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'finance_approve'), '|', ('department_id', '=', False),
                     ('department_id', '=', employee.department_id.id)], limit=1, order='sequence asc')

                ceo_user_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'ceo'), '|', ('department_id', '=', False),
                     ('department_id', '=', employee.department_id.id)], limit=1, order='sequence asc')

                if rec.amount > rec.type.ceo_limit:
                    rec.state = 'ceo'
                    rec.update_authorized_users()
                    for user in ceo_user_to_approve.user_ids:
                        notification_ids.append((0, 0, {
                            'res_partner_id': user.partner_id.id,
                            'notification_type': 'inbox'
                        }))
                elif hr_user_to_approve and rec.payment_type_name in ('Salaries', 'Expenses', 'Loan', 'Petty Cash'):
                    rec.state = 'hr'
                    # rec.update_approve_to_run()
                    rec.update_authorized_users()
                    for user in hr_user_to_approve.user_ids:
                        notification_ids.append((0, 0, {
                            'res_partner_id': user.partner_id.id,
                            'notification_type': 'inbox'
                        }))

                    rec.send_notification(notification_ids)
                elif finance_approve_user_to_approve:
                    rec.state = 'finance_approve'
                    # rec.update_approve_to_run()
                    rec.update_authorized_users()
                    for user in finance_approve_user_to_approve.user_ids:
                        notification_ids.append((0, 0, {
                            'res_partner_id': user.partner_id.id,
                            'notification_type': 'inbox'
                        }))

                    rec.send_notification(notification_ids)
                else:
                    rec.state = 'done'
                    rec.create_entry_and_payment()
                    rec.update_authorized_users()

    def action_ceo_approve(self):
        for rec in self:
            employee = rec.env['hr.employee'].search([('user_id', '=', rec.env.user.id)], limit=1)
            user_did_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'ceo'), ('user_ids', 'in', rec.env.user.id),
                 '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)]
                , limit=1, order='sequence asc')
            rec.update_history_approval_lines(user_did_approve)
            users_already_approved = rec.history_approval.filtered(
                lambda line: line.state == 'ceo').mapped('assignee')

            user_to_approve = rec.env['approve.cycle'].search([
                ('stage', '=', 'ceo'), ('user_ids', 'not in', users_already_approved.ids),
                '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)],
                limit=1, order='sequence asc')
            notification_ids = []
            if user_to_approve:
                for user in user_to_approve.user_ids:
                    notification_ids.append((0, 0, {
                        'res_partner_id': user.partner_id.id,
                        'notification_type': 'inbox'
                    }))

                rec.send_notification(notification_ids)
            else:

                hr_approve_user_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'hr'),
                     '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)
                     ], limit=1, order='sequence asc')

                if hr_approve_user_to_approve:
                    rec.state = 'hr'
                    # rec.update_approve_to_run()
                    rec.update_authorized_users()
                    for user in hr_approve_user_to_approve.user_ids:
                        notification_ids.append((0, 0, {
                            'res_partner_id': user.partner_id.id,
                            'notification_type': 'inbox'
                        }))

                    rec.send_notification(notification_ids)
                else:
                    rec.state = 'done'
                    rec.create_entry_and_payment()
                    rec.update_authorized_users()

    def action_hr_approve(self):
        for rec in self:
            employee = rec.env['hr.employee'].search([('user_id', '=', rec.env.user.id)], limit=1)
            user_did_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'hr'), ('user_ids', 'in', rec.env.user.id),
                 '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)]
                , limit=1, order='sequence asc')
            rec.update_history_approval_lines(user_did_approve)
            users_already_approved = rec.history_approval.filtered(
                lambda line: line.state == 'hr').mapped('assignee')

            user_to_approve = rec.env['approve.cycle'].search([
                ('stage', '=', 'hr'), ('user_ids', 'not in', users_already_approved.ids),
                '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)],
                limit=1, order='sequence asc')
            notification_ids = []
            if user_to_approve:
                for user in user_to_approve.user_ids:
                    notification_ids.append((0, 0, {
                        'res_partner_id': user.partner_id.id,
                        'notification_type': 'inbox'
                    }))

                rec.send_notification(notification_ids)
            else:

                finance_approve_user_to_approve = rec.env['approve.cycle'].search(
                    [('stage', '=', 'finance_approve'),
                     '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)
                     ], limit=1, order='sequence asc')

                if finance_approve_user_to_approve:
                    rec.state = 'finance_approve'
                    # rec.update_approve_to_run()
                    rec.update_authorized_users()
                    for user in finance_approve_user_to_approve.user_ids:
                        notification_ids.append((0, 0, {
                            'res_partner_id': user.partner_id.id,
                            'notification_type': 'inbox'
                        }))

                    rec.send_notification(notification_ids)
                else:
                    rec.state = 'done'
                    rec.create_entry_and_payment()
                    rec.update_authorized_users()

    def action_finance_approve(self):
        for rec in self:
            employee = rec.env['hr.employee'].search([('user_id', '=', rec.env.user.id)], limit=1)
            user_did_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'finance_approve'), ('user_ids', 'in', rec.env.user.id),
                 '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)],
                limit=1,
                order='sequence asc')

            rec.update_history_approval_lines(user_did_approve)
            users_already_approved = rec.history_approval.filtered(
                lambda line: line.state == 'finance_approve').mapped('assignee')
            user_to_approve = rec.env['approve.cycle'].search([('stage', '=', 'finance_approve'),
                                                               ('user_ids', 'not in', users_already_approved.ids),'|',('department_id','=',False),('department_id','=',employee.department_id.id)],
                                                              limit=1, order='sequence asc')
            notification_ids = []
            if user_to_approve:
                for user in user_to_approve.user_ids:
                    notification_ids.append((0, 0, {
                        'res_partner_id': user.partner_id.id,
                        'notification_type': 'inbox'
                    }))

                rec.send_notification(notification_ids)

            else:
                rec.state = 'done'
                rec.create_entry_and_payment()
                rec.update_authorized_users()

    def action_approve(self):
        for rec in self:
            employee = rec.env['hr.employee'].search([('user_id', '=', rec.env.user.id)], limit=1)
            head_of_department_user_to_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'head_of_department'),
                 ('did_approve', '=', False)
                    , '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)
                 ], limit=1, order='sequence asc')
            ceo_user_to_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'ceo'),
                 ('did_approve', '=', False)
                    , '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)
                 ], limit=1, order='sequence asc')
            hr_user_to_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'hr'),
                 ('did_approve', '=', False)
                    , '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)],
                limit=1, order='sequence asc')
            finance_approve_user_to_approve = rec.env['approve.cycle'].search(
                [('stage', '=', 'finance_approve'), ('did_approve', '=', False)
                    , '|', ('department_id', '=', False), ('department_id', '=', employee.department_id.id)],
                limit=1, order='sequence asc')
            notification_ids = []
            if head_of_department_user_to_approve:
                rec.state = 'head_of_department'
                # rec.update_approve_to_run()
                rec.update_authorized_users()
                for user in head_of_department_user_to_approve.user_ids:
                    print(user.name, 'nameeeeeee')
                    notification_ids.append((0, 0, {
                        'res_partner_id': user.partner_id.id,
                        'notification_type': 'inbox'
                    }))

                rec.send_notification(notification_ids)
            elif ceo_user_to_approve and rec.amount > rec.type.ceo_limit:
                rec.state = 'ceo'
                # rec.update_approve_to_run()
                rec.update_authorized_users()
                for user in ceo_user_to_approve.user_ids:
                    notification_ids.append((0, 0, {
                        'res_partner_id': user.partner_id.id,
                        'notification_type': 'inbox'
                    }))

                rec.send_notification(notification_ids)
            elif hr_user_to_approve and rec.payment_type_name in ('Salaries', 'Expenses', 'Loan', 'Petty Cash'):
                    rec.state = 'hr'
                    # rec.update_approve_to_run()
                    rec.update_authorized_users()
                    for user in hr_user_to_approve.user_ids:
                        notification_ids.append((0, 0, {
                            'res_partner_id': user.partner_id.id,
                            'notification_type': 'inbox'
                        }))

                    rec.send_notification(notification_ids)
            elif finance_approve_user_to_approve:
                    rec.state = 'finance_approve'
                    # rec.update_approve_to_run()
                    rec.update_authorized_users()
                    for user in finance_approve_user_to_approve.user_ids:
                        notification_ids.append((0, 0, {
                            'res_partner_id': user.partner_id.id,
                            'notification_type': 'inbox'
                        }))

                    rec.send_notification(notification_ids)

            else:
                rec.state = 'done'
                rec.create_entry_and_payment()
                rec.update_authorized_users()

    def action_cancel(self):
        for rec in self:
            rec.state = 'canceled'

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('payment.request')
        res = super(PaymentRequest, self).create(vals)
        res.update_approve_to_run()
        return res

    def button_open_payments(self):
        return {
            'name': "Payments",
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'context': {'create': False},
            'view_mode': 'list,form',
            'domain': [('payment_request_id', '=', self.id)]
        }

    def button_open_journal_entries(self):
        return {
            'name': "Journal Entry",
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'context': {'create': False},
            'view_mode': 'list,form',
            'domain': [('payment_request_id', '=', self.id)]
        }

    def send_notification(self, notification_ids):

        self.message_post(record_name='Payment Request', body=""" A new payment request is confirmed : """
                          , message_type="notification",
                          subtype_xmlid="mail.mt_comment",
                          author_id=self.create_uid.partner_id.id,
                          notification_ids=notification_ids)

    def send_rejection_notification(self, notification_ids):

        self.message_post(record_name='Payment Request', body=""" Payment request is rejected : """
                          , message_type="notification",
                          subtype_xmlid="mail.mt_comment",
                          author_id=self.create_uid.partner_id.id,
                          notification_ids=notification_ids)

    # def unlink(self):
    #     # OVERRIDE to unlink the inherited account.move (move_id field) as well.\
    #     if self.state != 'draft':
    #         raise ValidationError('Can not delete ' + self.state + ' record')
    #     super(PaymentRequest, self).unlink()

    def _get_previous_state(self, state):
        for rec in self:
            approve_lines = rec.env['approve.to.run'].search([('payment_request_id', '=', rec.id),
                                                              ('state', '!=', rec.state)])
            hr_lines = approve_lines.filtered(lambda line: line.state == 'hr')
            head_lines = approve_lines.filtered(lambda line: line.state == 'head_of_department')
            ceo_lines = approve_lines.filtered(lambda line: line.state == 'ceo')

            if hr_lines and rec.state == 'hr':
                rec.state = 'ceo'
            elif hr_lines and rec.state != 'hr':
                if rec.state == 'finance_approve':
                    rec.state = 'hr'
                elif rec.state == 'ceo' and head_lines:
                    rec.state = 'head_of_department'
                elif rec.state == 'head_of_department':
                    rec.state = 'draft'

            elif ceo_lines and rec.state == 'ceo':
                rec.state = 'head_of_department'

            elif ceo_lines and rec.state != 'ceo':
                if rec.state == 'finance_approve' and hr_lines:
                    rec.state = 'hr'
                elif rec.state == 'hr':
                    rec.state = 'ceo'
                elif rec.state == 'head_of_department' and head_lines:
                    rec.state = 'draft'

            elif head_lines and rec.state == 'head_of_department':
                rec.state = 'draft'

            elif head_lines and rec.state != 'head_of_department':
                if rec.state == 'finance_approve' and hr_lines:
                    rec.state = 'hr'
                elif rec.state == 'hr' and ceo_lines:
                    rec.state = 'ceo'
                elif rec.state == 'ceo':
                    rec.state = 'head_of_department'



            else:
                rec.state = 'draft'


