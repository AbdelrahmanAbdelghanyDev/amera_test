# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class HistoryReject(models.Model):
    _name = "history.reject"

    payment_request_id = fields.Many2one('payment.request')
    assignee = fields.Many2one('res.users')
    reject_date = fields.Datetime()
    state = fields.Selection([('draft', 'Draft'),
                              ('head_of_department', 'Head Of Department'),
                              ('ceo', 'CEO'),
                              ('hr', 'Hr'),
                              ('finance_approve', 'Finance Approve'),
                              ('done', 'Done')])
    reject_reason = fields.Char()
