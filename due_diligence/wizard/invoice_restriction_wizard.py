from odoo import fields, models, api
from odoo.exceptions import UserError


class InvoiceRestrictionWizard(models.TransientModel):
    _name = 'invoice.restriction.wizard'
    _description = 'Invoice Restriction Wizard'

    partner_id = fields.Many2one('res.partner', string='Customer', required=True)
    override_reason = fields.Text(string='Override Reason', required=True)
    note = fields.Text(string='Note')

    def action_override(self):
        """Override the invoice restriction"""
        self.ensure_one()
        active_ids = self.env.context.get('active_ids', [])
        if active_ids:
            invoices = self.env['account.move'].browse(active_ids)
            for invoice in invoices:
                invoice.write({
                    'due_diligence_override_reason': self.override_reason,
                    'due_diligence_override_user_id': self.env.user.id,
                    'due_diligence_checked': True,
                })
                invoice.message_post(
                    body=f'Due diligence override applied. Reason: {self.override_reason}'
                )
        return {'type': 'ir.actions.act_window_close'}