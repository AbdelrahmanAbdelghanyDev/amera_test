# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class PaymentRequestConf(models.Model):
    _name = "payment.request.conf"
    _rec_name = "type_name"

    payment_type = fields.Many2one('payment.type')
    name = fields.Char()
    type_ids = fields.Many2many('conf.types')
    type_name = fields.Char(related='type_ids.name')
    payment_type_ids = fields.Many2many('payment.type', compute='_get_payment_types')
    ceo_limit = fields.Float(string="CEO Limit")

    @api.depends('name', 'type_name')
    def name_get(self):
        result = []
        for record in self:
            name = record.type_name
            if record.name:
                if self._context.get('append_type_name'):
                    name = record.name
            result.append((record.id, name))
        return result

    @api.depends('type_ids')
    def _get_payment_types(self):
        for rec in self:
            collect_types = []
            two_type = 0
            if rec.type_ids:
                payment_type_ids = []
                for type in rec.type_ids:
                    if type.name == 'Bank':
                        two_type += 1
                        if two_type == 2:
                            collect_types = []
                            payments = rec.env['payment.type'].search([('name', 'in', (
                                'Vendor Payment', 'Salaries', 'Partner Transfer', 'Petty Cash'))])
                            collect_types.append(payments)

                        else:
                            payments = rec.env['payment.type'].search(
                                [('name', 'in', ('Issuing Checks', 'Vendor Payment',
                                                 'Facility Payment',
                                                 'Internal Transfer',
                                                 'Related Company Transfer',
                                                 'Petty Cash',
                                                 'Salaries', 'Partner Transfer'))])
                            collect_types.append(payments)
                    if type.name == 'Cash':
                        two_type += 1
                        if two_type == 2:
                            collect_types = []
                            payments = rec.env['payment.type'].search(
                                [('name', 'in', (
                                            'Vendor Payment', 'Salaries', 'Partner Transfer', 'Petty Cash'))])
                            collect_types.append(payments)
                        else:
                            payments = rec.env['payment.type'].search([('name', 'in', (
                                'Vendor Payment', 'Salaries', 'Partner Transfer', 'Petty Cash', 'Expenses', 'Loan'))])
                            collect_types.append(payments)
                    elif type.name == 'Check Request':
                            payments = rec.env['payment.type'].search([('name', 'in', (
                                'Vendor Payment', 'Expenses', 'Related Company Transfer', 'Fixed Assets',
                                'Third Party Partner', "Funding For Company Safe"))])
                            collect_types.append(payments)
                    elif type.name == 'LC':
                        payments = rec.env['payment.type'].search([('name', '=', 'LC')])
                        collect_types.append(payments)
                    elif type.name == 'LG':
                        payments = rec.env['payment.type'].search([('name', '=', 'LG')])
                        collect_types.append(payments)
                    elif type.name == 'Short Term Loan':
                        payments = rec.env['payment.type'].search([('name', '=', 'Short Term Loan')])
                        collect_types.append(payments)
                    elif type.name == 'Long Term Loan':
                        payments = rec.env['payment.type'].search([('name', '=', 'Long Term Loan')])
                        collect_types.append(payments)
                    elif type.name == 'Over Draft':
                        payments = rec.env['payment.type'].search([('name', '=', 'Over Draft')])
                        collect_types.append(payments)
                print(collect_types)
                all_ids = []
                for pay_type in collect_types:
                    for type in pay_type:
                        payment_type_ids.append((4, type.id))
                rec.payment_type_ids = payment_type_ids
            else:
                rec.payment_type_ids = False

    @api.constrains('type_ids')
    def prevent_cash_bank(self):
        for rec in self:
            count = 0
            count_prev = 0
            if len(rec.type_ids) > 1:
                for type in rec.type_ids:
                    if type.name == 'Bank':
                        count += 1
                    elif type.name == 'Cash':
                        count += 1
                    if (type.name == 'LC' or type.name == 'LG' or type.name == 'Over Draft' or
                            type.name == 'Long Term Loan' or type.name == 'Short Term Loan'):
                        count_prev += count + 1
                if count_prev > 0:
                    raise ValidationError('Please Allowed To Enter Bank and Cash Both only')

    @api.model
    def create(self, vals):
        if vals.get('name', False):
            vals['name'] = vals.get('name', '').lower()
        return super(PaymentRequestConf, self).create(vals)

    def write(self, vals):
        if vals.get('name', False):
            vals['name'] = vals.get('name', '').lower()
        return super(PaymentRequestConf, self).write(vals)

    # @api.model
    # def default_get(self, fields):
    #     res = super(PaymentRequestConf, self).default_get(fields)
    #     res['payment_type'] = self.env.ref('amira_payment_request.internal_transfer').id
    #     return res