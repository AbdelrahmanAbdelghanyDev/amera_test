from odoo import fields, models, api
from odoo.exceptions import ValidationError


class LCConfiguration(models.Model):
    _name = 'lc.configuration'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char()

    lc_acceptances_id = fields.Many2one('account.account')

    lc_trust_receipts_id = fields.Many2one('account.account')
