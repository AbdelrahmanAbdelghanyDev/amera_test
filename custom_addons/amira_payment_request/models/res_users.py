# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class ResUsers(models.Model):
    _inherit = 'res.users'



    def get_head_of_department_users(self):
        for rec in self:
            lines = rec.env['approve.cycle'].search([('stage','=','head_of_department')])
            approved_users = []
            for line in lines:
                approved_users.append(line.user_id.id)
            return approved_users
