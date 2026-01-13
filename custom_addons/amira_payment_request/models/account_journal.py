from odoo import fields, models , api

class AccountJournal(models.Model):
    _inherit = 'account.journal'

    lg = fields.Boolean(string='Is LG')
    lc = fields.Boolean(string='Is LC')

    # payment_request_id = fields.Many2one('payment.request')
    # def _default_inbound_payment_methods(self):
    #     if self.payment_request_id:
    #         return self.env.ref('account_batch_payment.account_payment_method_batch_deposit')
    #     else:
    #
    #        return self.env.ref('account.account_payment_method_manual_in')
    #
    # def _default_outbound_payment_methods(self):
    #     if self.payment_request_id:
    #         return self.env.ref('triosoftchecks_v2.account_payment_method_batch_out')
    #     else:
    #
    #         return self.env.ref('account.account_payment_method_manual_out')