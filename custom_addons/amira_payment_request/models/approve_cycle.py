# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class ApproveCycle(models.Model):
    _name = "approve.cycle"

    stage = fields.Selection([('head_of_department', 'Head Of Department'),
                              ('ceo', 'CEO'),
                              ('hr', 'HR'),
                              ('finance_approve', 'Finance Approve')],
                             required=True)
    user_ids = fields.Many2many('res.users', string='Users')
    did_approve = fields.Boolean()


    # @api.depends('user_id')
    # def get_department(self):
    #     for rec in self:
    #       employee =  rec.env['hr.employee'].search([('user_id','=',rec.user_id.id)],limit=1)
    #       if employee:
    #          rec.department = employee.department_id.id
    #       else:
    #           rec.department = False
    department_id = fields.Many2one('hr.department')
    sequence = fields.Integer()