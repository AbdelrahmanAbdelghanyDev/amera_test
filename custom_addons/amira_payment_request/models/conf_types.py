# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta


class ConfTypes(models.Model):
    _name = "conf.types"


    name = fields.Char()
