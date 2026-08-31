from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
from odoo.tools.translate import _


class AccountMove(models.Model):
    _inherit = 'account.move'

    due_diligence_checked = fields.Boolean(
        string='Due Diligence Checked',
        default=False,
        help='Indicates if due diligence has been checked for this invoice'
    )
    due_diligence_override_reason = fields.Text(
        string='Override Reason',
        help='Reason for overriding due diligence requirement'
    )
    due_diligence_override_user_id = fields.Many2one(
        'res.users',
        string='Override By',
        default=lambda self: self.env.user
    )

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to check due diligence before invoice creation"""
        for vals in vals_list:
            if vals.get('move_type') in ['out_invoice', 'out_refund']:
                partner_id = vals.get('partner_id')
                if partner_id:
                    partner = self.env['res.partner'].browse(partner_id)
                    can_create, reason = partner.can_create_invoice()
                    if not can_create:
                        raise UserError(_(
                            'Cannot create invoice. %s\n'
                            'Please complete the due diligence process for this customer first.'
                        ) % reason)
        return super(AccountMove, self).create(vals_list)

    def write(self, vals):
        """Override write to check due diligence when posting invoice"""
        for invoice in self:
            if vals.get('state') == 'posted' and invoice.move_type in ['out_invoice', 'out_refund']:
                if invoice.partner_id:
                    can_create, reason = invoice.partner_id.can_create_invoice()
                    if not can_create and not invoice.due_diligence_override_reason:
                        raise UserError(_(
                            'Cannot post invoice. %s\n'
                            'Please complete the due diligence process for the customer or provide an override reason.'
                        ) % reason)
        return super(AccountMove, self).write(vals)

    def action_post(self):
        """Override post to enforce due diligence check"""
        for invoice in self:
            if invoice.move_type in ['out_invoice', 'out_refund']:
                partner = invoice.partner_id
                company = self.env.company
                
                if company.due_diligence_enabled and company.invoice_restriction_enabled:
                    if not partner.due_diligence_completed:
                        if not invoice.due_diligence_override_reason:
                            raise UserError(_(
                                'Due diligence not completed for customer: %s\n'
                                'Please complete the due diligence process or provide an override reason.'
                            ) % partner.name)
                        else:
                            # Log the override
                            invoice.message_post(
                                body=_(
                                    'Invoice created with due diligence override. Reason: %s'
                                ) % invoice.due_diligence_override_reason,
                                author_id=self.env.user.id
                            )
        return super(AccountMove, self).action_post()

    def action_check_due_diligence(self):
        """Check and update due diligence status for invoice"""
        self.ensure_one()
        if self.partner_id:
            partner = self.partner_id
            if partner.due_diligence_completed:
                self.due_diligence_checked = True
            else:
                raise UserError(_(
                    'Due diligence is not completed for customer: %s' % partner.name
                ))