from odoo import fields, models, api


class ResCompany(models.Model):
    _inherit = 'res.company'

    due_diligence_enabled = fields.Boolean(
        string='Enable Due Diligence Process',
        help='Enable document verification workflow for customers',
        default=False
    )
    due_diligence_document_ids = fields.One2many(
        'due.diligence.document.type',
        'company_id',
        string='Document Types'
    )
    invoice_restriction_enabled = fields.Boolean(
        string='Restrict Invoice Creation',
        help='Prevent invoice creation until due diligence is completed',
        default=True
    )

    def action_open_document_types(self):
        """Open document types configuration"""
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'due_diligence.action_due_diligence_document_type'
        )
        action['context'] = {
            'default_company_id': self.id,
        }
        return action


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    due_diligence_enabled = fields.Boolean(
        string='Enable Due Diligence Process',
        related='company_id.due_diligence_enabled',
        readonly=False
    )
    invoice_restriction_enabled = fields.Boolean(
        string='Restrict Invoice Creation',
        related='company_id.invoice_restriction_enabled',
        readonly=False
    )

    def action_open_document_types(self):
        """Open document types configuration from settings"""
        return self.env.company.action_open_document_types()