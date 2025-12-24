from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError



class AccountPayment(models.Model):
    _inherit = "account.payment"


    payment_register_ids = fields.One2many(
        comodel_name='payment.register.lines',
        inverse_name='payment_id',
        string='payment_id',
        required=False)

    def _synchronize_from_moves(self, changed_fields):
        ''' Update the account.payment regarding its related account.move.
        Also, check both models are still consistent.
        :param changed_fields: A set containing all modified fields on account.move.
        '''
        if self._context.get('skip_account_move_synchronization'):
            return

        for pay in self.with_context(skip_account_move_synchronization=True):

            # After the migration to 14.0, the journal entry could be shared between the account.payment and the
            # account.bank.statement.line. In that case, the synchronization will only be made with the statement line.
            if pay.move_id.statement_line_id:
                continue

            move = pay.move_id
            move_vals_to_write = {}
            payment_vals_to_write = {}

            if 'journal_id' in changed_fields:
                if pay.journal_id.type not in ('bank', 'cash'):
                    raise UserError(_("A payment must always belongs to a bank or cash journal."))

            if 'line_ids' in changed_fields:
                all_lines = move.line_ids
                liquidity_lines, counterpart_lines, writeoff_lines = pay._seek_for_lines()
                print("liquidity_lines len : ",len(liquidity_lines))
                print("counterpart_lines len : ",len(counterpart_lines))
                print("counterpart_lines  : ",counterpart_lines)
                print("liquidity_lines : ",liquidity_lines)
                # print("liquidity_lines : ",liquidity_lines.account_id.id)

                # if self.payment_method_code == 'check_printing' and liquidity_lines.account_id.id == self.journal_id.default_account_id.id:
                #         print("enter cond")
                #         liquidity_lines.account_id = self.journal_id.notes_payable.id
                #         liquidity_lines.currency_id = self.journal_id.currency_id.id
                if pay.payment_method_code == 'check_printing'   :
                        print("enter cond new test")
                        print("enter cond new test",pay.journal_id)
                        print("enter cond new test",pay.journal_id)
                        print("enter cond new test",pay.journal_id.notes_payable)
                        liquidity_lines.account_id = pay.journal_id.notes_payable.id
                        liquidity_lines.currency_id = pay.currency_id.id
                        liquidity_lines.update({
                            'account_id': pay.journal_id.notes_payable.id,
                            'currency_id': pay.currency_id.id,
                        })
                        print("liquidity_lines : ", liquidity_lines.account_id.id)

                if pay.payment_method_code == 'batch_payment':
                        print("enter cond 2")
                        liquidity_lines.account_id = pay.journal_id.default_account_id.id
                        liquidity_lines.currency_id = pay.currency_id.id
                        liquidity_lines.name        = 'Receive Money (Batch Deposit)'
                print("liquidity_lines : ",liquidity_lines.account_id.id)
                print("liquidity_lines : ",liquidity_lines.currency_id)

                # if len(liquidity_lines) != 1 or len(counterpart_lines) != 1:
                #     raise UserError(_(
                #         "The journal entry %s reached an invalid state relative to its payment.\n"
                #         "To be consistent, the journal entry must always contains:\n"
                #         "- one journal item involving the outstanding payment/receipts account.\n"
                #         "- one journal item involving a receivable/payable account.\n"
                #         "- optional journal items, all sharing the same account.\n\n"
                #     ) % move.display_name)

                # if writeoff_lines and len(writeoff_lines.account_id) != 1:
                #     raise UserError(_(
                #         "The journal entry %s reached an invalid state relative to its payment.\n"
                #         "To be consistent, all the write-off journal items must share the same account."
                #     ) % move.display_name)

                if any(line.currency_id != all_lines[0].currency_id for line in all_lines):
                    raise UserError(_(
                        "The journal entry %s reached an invalid state relative to its payment.\n"
                        "To be consistent, the journal items must share the same currency."
                    ) % move.display_name)

                if any(line.partner_id != all_lines[0].partner_id for line in all_lines):
                    raise UserError(_(
                        "The journal entry %s reached an invalid state relative to its payment.\n"
                        "To be consistent, the journal items must share the same partner."
                    ) % move.display_name)

                if counterpart_lines.account_id.user_type_id.type == 'receivable':
                    partner_type = 'customer'
                else:
                    partner_type = 'supplier'
                if liquidity_lines:
                    liquidity_amount = liquidity_lines.amount_currency

                    move_vals_to_write.update({
                        'currency_id': liquidity_lines.currency_id.id,
                        'partner_id': liquidity_lines.partner_id.id,
                    })
                    payment_vals_to_write.update({
                        'amount': abs(liquidity_amount),
                        'payment_type': 'inbound' if liquidity_amount > 0.0 else 'outbound',
                        'partner_type': partner_type,
                        'currency_id': liquidity_lines.currency_id.id,
                        'destination_account_id': counterpart_lines.account_id.id,
                        'partner_id': liquidity_lines.partner_id.id,
                    })

            move.write(move._cleanup_write_orm_values(move, move_vals_to_write))
            pay.write(move._cleanup_write_orm_values(pay, payment_vals_to_write))

    def _prepare_move_line_default_vals(self, write_off_line_vals=None, force_balance=None):
        ''' Prepare the dictionary to create the default account.move.lines for the current payment.
        :param write_off_line_vals: Optional list of dictionaries to create a write-off account.move.line easily containing:
            * amount:       The amount to be added to the counterpart amount.
            * name:         The label to set on the line.
            * account_id:   The account on which create the write-off.
        :param force_balance: Optional balance.
        :return: A list of python dictionary to be passed to the account.move.line's 'create' method.
        '''
        self.ensure_one()
        write_off_line_vals = write_off_line_vals or {}

        if not self.outstanding_account_id:
            raise UserError(_(
                "You can't create a new payment without an outstanding payments/receipts account set either on the company or the %s payment method in the %s journal.",
                self.payment_method_line_id.name, self.journal_id.display_name))

        # Compute amounts.
        write_off_amount_currency = write_off_line_vals.get('amount', 0.0)
        amount = write_off_line_vals.get('amount', 0.0)

        if self.payment_type == 'inbound':
            # Receive money.
            liquidity_amount_currency = self.amount
        elif self.payment_type == 'outbound':
            # Send money.
            liquidity_amount_currency = -self.amount
            write_off_amount_currency *= -1
        else:
            liquidity_amount_currency = write_off_amount_currency = 0.0

        write_off_balance = self.currency_id._convert(
            write_off_amount_currency,
            self.company_id.currency_id,
            self.company_id,
            self.date,
        )
        liquidity_balance = self.currency_id._convert(
            liquidity_amount_currency,
            self.company_id.currency_id,
            self.company_id,
            self.date,
        )
        counterpart_amount_currency = -liquidity_amount_currency - write_off_amount_currency

        total = sum(line.amount for line in self.payment_register_ids)
        counterpart_balance = -liquidity_balance - (total if total else 0.0) - write_off_balance

        currency_id = self.currency_id.id
        liquidity_line_name = self.payment_reference or (self.memo or _("Payment"))
        counterpart_line_name = liquidity_line_name

        # v18 removed _prepare_payment_display_name and _get_default_line_name,
        # so we just build a descriptive default label manually.
        default_line_name = "%s %s %s" % (
            _("Payment"),
            self.partner_id.display_name or "",
            self.date.strftime("%Y-%m-%d"),
        )

        if self.payment_type == 'outbound':
            line_vals_list = [
                # Liquidity line.
                {
                    'name': liquidity_line_name or default_line_name,
                    'date_maturity': self.date,
                    'amount_currency': liquidity_amount_currency,
                    'currency_id': currency_id,
                    'debit': liquidity_balance if liquidity_balance > 0.0 else 0.0,
                    'credit': -liquidity_balance if liquidity_balance < 0.0 else 0.0,
                    'partner_id': self.partner_id.id,
                    'account_id': self.outstanding_account_id.id,
                },
                # Receivable / Payable.
                {
                    'name': self.payment_reference or default_line_name,
                    'date_maturity': self.date,
                    'amount_currency': counterpart_amount_currency,
                    'currency_id': currency_id,
                    'debit': counterpart_balance if counterpart_balance > 0.0 else 0.0,
                    'credit': -counterpart_balance if counterpart_balance < 0.0 else 0.0,
                    'partner_id': self.partner_id.id,
                    'account_id': self.destination_account_id.id,
                },
            ]
            print('write_off_line_vals >>', write_off_line_vals)
            print('self.outstanding_account_id.id >>', self.outstanding_account_id.id)
            print('self.destination_account_id.id >>', self.destination_account_id.id)
            if not self.currency_id.is_zero(write_off_amount_currency):
                # Write-off line.
                line_vals_list.append({
                    'name': write_off_line_vals.get('name') or default_line_name,
                    'amount_currency': write_off_amount_currency,
                    'currency_id': currency_id,
                    'debit': write_off_balance if write_off_balance > 0.0 else 0.0,
                    'credit': -write_off_balance if write_off_balance < 0.0 else 0.0,
                    'partner_id': self.partner_id.id,
                    'account_id': write_off_line_vals.get('account_id'),
                })
            print('line_vals_list >>', line_vals_list)
        else:
            print('start here >>')
            line_vals_list = [
                # Liquidity line.
                {
                    'name': liquidity_line_name or default_line_name,
                    'date_maturity': self.date,
                    'amount_currency': liquidity_amount_currency,
                    'currency_id': currency_id,
                    'debit': liquidity_balance if liquidity_balance > 0.0 else 0.0,
                    'credit': -liquidity_balance if liquidity_balance < 0.0 else 0.0,
                    'partner_id': self.partner_id.id,
                    'account_id': self.outstanding_account_id.id,
                },
                # Receivable / Payable.
                {
                    'name': self.payment_reference or default_line_name,
                    'date_maturity': self.date,
                    'amount_currency': counterpart_amount_currency,
                    'currency_id': currency_id,
                    'debit': counterpart_balance if counterpart_balance > 0.0 else 0.0,
                    'credit': -counterpart_balance if total == 0.0 else -counterpart_balance - total,
                    'partner_id': self.partner_id.id,
                    'account_id': self.destination_account_id.id,
                },
            ]
            print('line_vals_list else >>', line_vals_list)

            if total == 0.0:
                if not self.currency_id.is_zero(write_off_amount_currency):
                    # Write-off line.
                    line_vals_list.append({
                        'name': write_off_line_vals.get('name') or default_line_name,
                        'amount_currency': write_off_amount_currency,
                        'currency_id': currency_id,
                        'debit': write_off_balance if write_off_balance > 0.0 else 0.0,
                        'credit': -write_off_balance if write_off_balance < 0.0 else 0.0,
                        'partner_id': self.partner_id.id,
                        'account_id': write_off_line_vals.get('account_id'),
                    })
            else:
                for line in self.payment_register_ids:
                    line_vals_list.append({
                        'name': line.writeoff_label,
                        'amount_currency': line.amount,
                        'currency_id': currency_id,
                        'debit': line.amount,
                        'credit': 0.0,
                        'partner_id': self.partner_id.id,
                        'account_id': line.account_id.id,
                    })
        return line_vals_list


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'


    writeoff_account_id = fields.Many2one('account.account', string="Difference Account", copy=False,
        domain="[('deprecated', '=', False), ('company_id', '=', company_id)]", required=False)
    
    payment_register_lines = fields.One2many(
        comodel_name='payment.register.lines',
        inverse_name='payment_register_id',
        string='Payment_register_lines',
        required=False)

    bank_name = fields.Char()
    check_number_2 = fields.Char(store=True  ,readonly=False,string="Check Number" )
    ref_coll_batch = fields.Date()
    move_date = fields.Date()
    due_date = fields.Date()
    actual_date = fields.Date()
    remaining = fields.Float(
        string='Remaining',
        compute="_compute_remaining",
        required=False)

    @api.depends('payment_register_lines', 'payment_difference')
    def _compute_remaining(self):
        for rec in self:
            total = 0
            for line in rec.payment_register_lines:
                total += line.amount
            rec.remaining = rec.payment_difference - total


    

    @api.constrains('payment_register_lines')
    def _check_payment_register_lines(self):
        total = 0
        for line in self.payment_register_lines:
            total += line.amount
        if total > self.payment_difference:
            raise ValidationError(_("You Should not Exceed Your Payment Diff : %(exp)s", exp=self.payment_difference))

    def _create_payment_vals_from_wizard(self,batch_result):
        payment_vals = {
            'date': self.payment_date,
            'amount': self.amount,
            'bank_name': self.bank_name,
            'check_number_2': self.check_number_2,
            'ref_coll_batch': self.ref_coll_batch,
            'move_date': self.move_date,
            'due_date': self.due_date,
            'actual_date': self.actual_date,
            'payment_type': self.payment_type,
            'partner_type': self.partner_type,
            'memo': self.communication,
            'journal_id': self.journal_id.id,
            'currency_id': self.currency_id.id,
            'partner_id': self.partner_id.id,
            'partner_bank_id': self.partner_bank_id.id,
            'payment_method_line_id': self.payment_method_line_id.id,
            'destination_account_id': self.line_ids[0].account_id.id,

        }

        if not self.currency_id.is_zero(self.payment_difference) and self.payment_difference_handling == 'reconcile':
            payment_vals['write_off_line_vals'] = {
                'name': self.writeoff_label,
                'amount': self.payment_difference,
                'account_id': self.writeoff_account_id.id,
            }

        if self.payment_difference_handling == 'reconcile':
            payment_vals['payment_register_ids'] = self.payment_register_lines

        return payment_vals



class PaymentRegisterLines(models.TransientModel):
    _name = 'payment.register.lines'


    payment_id = fields.Many2one(
        comodel_name='account.payment',
        string='payment_id',
        required=False)

    payment_register_id = fields.Many2one(
        comodel_name='account.payment.register',
        string='payment_register_id',
        required=False)

    amount = fields.Float(
        string='Amount',
        required=False)

    account_id = fields.Many2one('account.account', string="Account", copy=False,
                                       domain="[('deprecated', '=', False)]")

    writeoff_label = fields.Char(string='Journal Item Label', default='Write-Off',
        help='Change label of the counterpart that will hold the payment difference')