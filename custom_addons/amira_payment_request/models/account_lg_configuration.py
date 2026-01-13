
from odoo import fields, models, api
from odoo.exceptions import ValidationError


class LGConfiguration(models.Model):
    _name = 'lg.configuration'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char()

    type = fields.Selection([
        ('initial', 'Initial'),
        ('payment', 'Payment'),
        ('final', 'Final'),
        ('retention', 'Retention'),
        ('lg', 'LG')
    ], string='Type')

    lg_account_id = fields.Many2one('account.account')

    lg_bank_account_id = fields.Many2one('account.account')

    covering_account_id = fields.Many2one('account.account')

    @api.constrains('type')
    def ignore_duplicate(self):
        for rec in self:
            for line in self.search([('id', '!=', rec.id)]):
                if line.type == rec.type :
                    raise ValidationError('Type Is Repeated.')
