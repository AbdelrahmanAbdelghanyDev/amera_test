# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class HistoryApproval(models.Model):
    _name = "history.approval"

    payment_request_id = fields.Many2one('payment.request')
    assignee = fields.Many2one('res.users')
    approve_date = fields.Datetime()
    state = fields.Selection([('draft', 'Draft'),
                              ('head_of_department', 'Head Of Department'),
                              ('ceo', 'CEO'),
                              ('hr', 'Hr'),
                              ('finance_approve', 'Finance Approve'),
                              ('done', 'Done')])
    sequence = fields.Integer()
