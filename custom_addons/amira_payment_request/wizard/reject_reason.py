from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date


class RejectWizard(models.TransientModel):
    _name = "reject.wizard"

    refuse_comment = fields.Char(string="Reject Reason")

    def do_refuse_action(self):
        payment_id = self.env.context.get('active_id')
        payment = self.env['payment.request'].browse(payment_id)
        payment.refuse_comment = self.refuse_comment
        notification_ids = []
        notification_ids.append((0, 0, {
            'res_partner_id': payment.create_uid.partner_id.id,
            'notification_type': 'inbox'
        }))

        payment.send_rejection_notification(notification_ids)
        payment.update_history_reject_lines()
        payment._get_previous_state(payment.state)
        payment.update_authorized_users()

