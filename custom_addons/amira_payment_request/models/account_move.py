# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError


class AccountMove(models.Model):
    _inherit = "account.move"

    payment_request_id = fields.Many2one('payment.request')
    long_term_loan = fields.Many2one('long.term.loan')
    short_term_loan = fields.Many2one('short.term.loan')
    lg_request_id = fields.Many2one('account.lg')
    lc_request_id = fields.Many2one('account.lc')
    over_draft_id = fields.Many2one('account.overdraft')
    long_term_loan_amount = fields.Float()
    short_term_loan_amount = fields.Float()
    overdraft_amount = fields.Float()
    salaries_amount = fields.Float()
    payment_type_id = fields.Many2one('payment.type')

    @api.model_create_multi
    def create(self, vals_list):
        moves = super(AccountMove, self).create(vals_list)
        print('vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv')
        if self.env.context.get('add_posted_journal'):
            moves.write({'state':'posted'})
        return moves

    def action_create_lc(self):
        for rec in self:
            if rec.partner_id.id:
                create_entry = rec.env['account.lc'].create({
                    'vendor_id': rec.partner_id.id,
                    'currency_id': rec.currency_id.id,
                    'amount': rec.amount_total,
                    # 'amount': rec.tax_totals['amount_total'],
                    'vendor_bill': rec.id,
                    'type': self.env.ref('amira_payment_request.lc_conf').id,
                    'invoice_amount': rec.amount_total,
                })
                action = {
                    'name': _("Journal Entry"),
                    'res_model': 'account.lc',
                    'type': 'ir.actions.act_window',
                    'view_mode': 'form',
                    'res_id': create_entry.id,


                }
                return action
            else:
                raise ValidationError('Please Enter vendor')

    # @api.constrains('long_term_loan_amount','short_term_loan_amount','overdraft_amount','salaries_amount')
    # def check_amounts(self):
    #     for rec in self:
    #         if rec.long_term_loan_amount:
    #             total_debit = sum(line.debit for line in rec.line_ids)
    #             total_credit = sum(line.credit for line in rec.line_ids)
    #             if max(total_debit,total_credit) != rec.long_term_loan_amount:
    #                 raise ValidationError('Please ! Total amount must be equal to long term loan amount ')
    #             rec.long_term_loan.state = 'close'
    #         elif rec.short_term_loan_amount:
    #             total_debit = sum(line.debit for line in rec.line_ids)
    #             total_credit = sum(line.credit for line in rec.line_ids)
    #             if max(total_debit,total_credit) != rec.short_term_loan_amount:
    #                 raise ValidationError('Please ! Total amount must be equal to short term loan amount ')
    #             rec.short_term_loan.state = 'close'
    #
    #
    #         elif rec.overdraft_amount:
    #             total_debit = sum(line.debit for line in rec.line_ids)
    #             total_credit = sum(line.credit for line in rec.line_ids)
    #             if max(total_debit,total_credit) != rec.overdraft_amount:
    #                 raise ValidationError('Please ! Total amount must be equal to overdraft amount ')
    #             rec.over_draft_id.state = 'close'
    #
    #         elif rec.salaries_amount:
    #             total_debit = sum(line.debit for line in rec.line_ids)
    #             total_credit = sum(line.credit for line in rec.line_ids)
    #             if max(total_debit,total_credit) != rec.salaries_amount:
    #                 raise ValidationError('Please ! Total amount must be equal to salaries amount ')
    #             rec.payment_request_id.state = 'close'
