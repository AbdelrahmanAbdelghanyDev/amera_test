from odoo import fields, models, api


class AccountFacility(models.Model):
    _name = 'account.facility'

    name = fields.Char()

    bank_id = fields.Many2one('account.journal')

    amount = fields.Monetary()

    currency_id = fields.Many2one('res.currency')

    company_currency = fields.Float(string='Amount in Company Currency')

    issuance_date = fields.Date()

    project_id = fields.Many2one('account.analytic.account')

    expiry_date = fields.Date()

    awb_bol_date = fields.Date(string='AWB / BOL Date')

    type = fields.Many2one('conf.types',readonly=True,string='Payment Type')

    account_type = fields.Char()

    invoice_amount = fields.Monetary(string="Invoice Amount Currency")

    invoice_company_amount = fields.Float(string='Invoice Amount in Company Currency')

    purpose = fields.Text()

    lc_payment_term = fields.Many2one('account.payment.term', string='LC Payment Term')

    bank_payment_term = fields.Many2one('account.payment.term', string='Bank Payment Term')

    bank_account_no = fields.Integer(string="Bank Account No.")

    partner_id = fields.Many2one('res.partner', string='Beneficiary')

    due_date = fields.Date()

    description = fields.Text()

    bank_account_number = fields.Char(string='Bank Account No')

    bank_loan_account = fields.Many2one('account.journal', string='Bank Loan Acc')

    payment_type = fields.Many2one('payment.type')

    number = fields.Char(string='LG No')

    end_date = fields.Date()

    refund_date = fields.Date()

    cover_percentage_amount = fields.Char()

    cover_percentage_amount_number = fields.Integer()

    cover_amount = fields.Monetary()

    cover_amount_company = fields.Monetary()

    facility_amount = fields.Float()

    extend_date = fields.Date()

    note = fields.Text()




# esraa
