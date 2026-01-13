from odoo import fields, models, api


class AccountOverDraft(models.Model):
    _name = 'account.overdraft'
    # _inherit = ['mail.thread','mail.activity.mixin']

    _inherit = ['mail.thread', 'mail.activity.mixin']
    # _inherit = ['mail.thread.cc',
    #             'mail.thread.blacklist',
    #             'mail.thread.phone',
    #             'mail.activity.mixin',
    #             'utm.mixin',
    #             'format.address.mixin',
    #             'mail.tracking.duration.mixin',
    #            ]
    name = fields.Char(readonly=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('settle', 'settle'),
        ('close', 'closed'),
    ], default='draft')

    bank_id = fields.Many2one('account.journal', string='Bank', domain=[('type', '=', 'bank')])

    amount = fields.Monetary(default=0.0)

    currency_id = fields.Many2one('res.currency')

    company_currency = fields.Float(string='Amount in Company Currency', compute='get_currency_amount')

    issuance_date = fields.Date()

    bank_account_no = fields.Integer(string="Bank Account No.")

    partner_id = fields.Many2one('res.partner',string='Beneficiary')

    due_date = fields.Date()

    type = fields.Many2one('conf.types', default=lambda self: self.env.ref('amira_payment_request.over_draft_conf'),
                           readonly=True)
    purpose = fields.Text()

    description = fields.Text()

    move_count = fields.Float(compute='get_move_count')

    @api.onchange('bank_id')
    def get_currency(self):
        for rec in self:
            rec.currency_id = rec.bank_id.currency_id.id

    def get_move_count(self):
        for rec in self:
            rec.move_count = rec.env['account.move'].search_count([('over_draft_id', '=', self.id)])

    def create_entry(self):
        return {
            'name': "Entry",
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_model': 'account.move',
            'context': {
                'default_over_draft_id': self.id,
                'default_overdraft_amount': self.amount,
                'default_payment_type_id': self.env.ref('amira_payment_request.over_draft_payment_type').id

            },
            'view_mode': 'form',
            # 'res_id': self.normal_deposit_id.id,
            # 'domain': [('payment_ids', 'in', self.id)]

        }

    def button_open_entries(self):
        return {
            'name': "Entries",
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'context': {'create': False},
            'view_mode': 'list,form',
            'domain': [('over_draft_id', '=', self.id)]
        }

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('account.overdraft')
        return super(AccountOverDraft, self).create(vals)

    @api.onchange('amount','currency_id')
    def get_currency_amount(self):
        self.company_currency = 0.0

        for rec in self:
            rate_obj = self.env['res.currency.rate'].search([('currency_id', '=', rec.currency_id.id)],
                                                            order='name desc',
                                                            limit=1).inverse_company_rate
            if rate_obj:
                rec.company_currency = rate_obj * rec.amount
            else:
                rec.company_currency = rec.amount

    def action_confirm(self):
        for rec in self:
            rec.state = 'settle'
            rec.env['account.facility'].create({
                'name': rec.name,
                'bank_id': rec.bank_id.id,
                'amount': rec.amount,
                'currency_id': rec.currency_id.id,
                'company_currency': rec.company_currency,
                'type': rec.type.id,
                'due_date': rec.due_date,
                'purpose': rec.purpose,
                'description': rec.description,
                'bank_account_no': rec.bank_account_no,
                'partner_id': rec.partner_id.id,

            })




