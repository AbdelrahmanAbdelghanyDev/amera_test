# -*- coding: utf-8 -*-
from odoo import api, fields, models, _, tools
from odoo.osv import expression
from odoo.exceptions import UserError, ValidationError


class AccountAccount(models.Model):
    _inherit = "account.account"

    facility = fields.Boolean()
    partner_transfer = fields.Boolean()
    related_company_transfer = fields.Boolean()
    loan = fields.Boolean()
    expenses = fields.Boolean()
    third_party_partner = fields.Boolean()
    petty_cash = fields.Boolean()

    fixed_assets = fields.Boolean()

    funding_for_company_safe = fields.Boolean(string="Funding For Company's Safe")

