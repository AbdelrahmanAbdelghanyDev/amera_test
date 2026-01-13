# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError


class PaymentRequestReason(models.Model):
    _name = "payment.request.reason"
    _rec_name = 'reason'

    reason = fields.Char()
    company_id = fields.Many2one('res.company',default=lambda self:self.env.company)

