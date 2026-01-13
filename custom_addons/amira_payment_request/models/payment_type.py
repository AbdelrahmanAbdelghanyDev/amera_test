# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class PaymentType(models.Model):
    _name = "payment.type"

    name = fields.Char()
    payment_request_id = fields.Many2one('payment.request')