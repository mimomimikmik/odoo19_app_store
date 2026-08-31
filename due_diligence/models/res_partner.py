from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
from odoo.tools.translate import _
import logging


_logger = logging.getLogger(__name__)

class ResPartner(models.Model):
    _inherit = 'res.partner'

    due_diligence_completed = fields.Boolean(
        string='Due Diligence Completed',
        default=False,
        tracking=True,
        help='Indicates if all required documents have been verified'
    )
    due_diligence_status = fields.Selection(
        selection=[
            ('not_started', 'Not Started'),
            ('in_progress', 'In Progress'),
            ('completed', 'Completed'),
            ('rejected', 'Rejected'),
        ],
        string='Due Diligence Status',
        default='not_started',
        tracking=True
    )
    due_diligence_document_ids = fields.One2many(
        'due.diligence.document',
        'partner_id',
        string='Due Diligence Documents'
    )
    due_diligence_date = fields.Date(
        string='Due Diligence Date',
        help='Date when due diligence was completed'
    )
    due_diligence_user_id = fields.Many2one(
        'res.users',
        string='Verified By',
        help='User who verified the due diligence'
    )
    due_diligence_notes = fields.Text(
        string='Due Diligence Notes',
        help='Additional notes about the verification process'
    )
    required_document_count = fields.Integer(
        string='Required Documents',
        compute='_compute_document_counts',
        store=True
    )
    verified_document_count = fields.Integer(
        string='Verified Documents',
        compute='_compute_document_counts',
        store=True
    )

    # Portal Access
    portal_due_diligence_document_count = fields.Integer(
        string='Portal Document Count',
        compute='_compute_portal_document_count'
    )
    portal_due_diligence_verified_count = fields.Integer(
        string='Portal Verified Count',
        compute='_compute_portal_document_count'
    )
    portal_due_diligence_pending_count = fields.Integer(
        string='Portal Pending Count',
        compute='_compute_portal_document_count'
    )
    portal_due_diligence_rejected_count = fields.Integer(
        string='Portal Rejected Count',
        compute='_compute_portal_document_count'
    )

    @api.depends('due_diligence_document_ids', 'due_diligence_document_ids.verified')
    def _compute_document_counts(self):
        for partner in self:
            documents = partner.due_diligence_document_ids
            partner.required_document_count = len(documents.filtered(lambda d: d.is_required))
            partner.verified_document_count = len(documents.filtered(lambda d: d.verified))

    @api.constrains('due_diligence_document_ids')
    def _check_due_diligence_documents(self):
        """Ensure all required documents for the partner's country are submitted"""
        for partner in self:
            if not partner.due_diligence_document_ids:
                continue
            
            required_docs = partner.due_diligence_document_ids.filtered(lambda d: d.is_required)
            unverified_docs = required_docs.filtered(lambda d: not d.verified)
            
            if unverified_docs and partner.due_diligence_completed:
                raise ValidationError(
                    _('Cannot mark due diligence as completed while there are unverified required documents: %s')
                    % ', '.join(unverified_docs.mapped('display_name'))
                )

    def _check_manager_access(self):
        """Check if current user has manager access"""
        if not self.env.user.has_group('due_diligence.group_due_diligence_manager'):
            raise UserError(_(
                'Only Due Diligence Managers can perform this action.\n'
                'Please contact your system administrator.'
            ))

    def action_start_due_diligence(self):
        """Start the due diligence process for the partner - ANY USER"""
        self.ensure_one()
        self.due_diligence_status = 'in_progress'
        
        # Create required document entries if they don't exist
        company = self.env.company
        if company.due_diligence_enabled:
            doc_types = company.due_diligence_document_ids
            existing_docs = self.due_diligence_document_ids.mapped('document_type_id')
            for doc_type in doc_types:
                if doc_type not in existing_docs:
                    self.env['due.diligence.document'].create({
                        'partner_id': self.id,
                        'document_type_id': doc_type.id,
                        'is_required': True,
                    })

        # Return action to refresh view without reloading whole page
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_complete_due_diligence(self):
        """Mark due diligence as completed - ONLY MANAGER"""
        self._check_manager_access()  # ✅ Cek akses manager
        self.ensure_one()
        
        # Check if all required documents are verified
        required_docs = self.due_diligence_document_ids.filtered(lambda d: d.is_required)
        unverified_docs = required_docs.filtered(lambda d: not d.verified)
        
        if unverified_docs:
            raise ValidationError(
                _('Cannot complete due diligence. The following required documents are not verified: %s')
                % ', '.join(unverified_docs.mapped('display_name'))
            )
        
        self.write({
            'due_diligence_completed': True,
            'due_diligence_status': 'completed',
            'due_diligence_date': fields.Date.today(),
            'due_diligence_user_id': self.env.user.id,
        })

    def action_reject_due_diligence(self):
        """Reject the due diligence process - ONLY MANAGER"""
        self._check_manager_access()  # ✅ Cek akses manager
        self.ensure_one()
        self.due_diligence_status = 'rejected'
        self.due_diligence_completed = False

    def action_reset_due_diligence(self):
        """Reset the due diligence process - ONLY MANAGER"""
        self._check_manager_access()  # ✅ Cek akses manager
        self.ensure_one()
        self.due_diligence_status = 'not_started'
        self.due_diligence_completed = False
        self.due_diligence_date = False
        self.due_diligence_user_id = False
        self.due_diligence_document_ids.unlink()

    def can_create_invoice(self):
        """Check if invoices can be created for this partner"""
        self.ensure_one()
        company = self.env.company
        
        if not company.due_diligence_enabled:
            return True, ''
        
        if not company.invoice_restriction_enabled:
            return True, ''
        
        if self.due_diligence_status == 'completed':
            return True, ''
        
        return False, _('Due diligence not completed for this customer')

    @api.model
    def get_company_due_diligence_enabled(self):
        """Check if due diligence is enabled for current company"""
        return self.env.company.due_diligence_enabled

    def _compute_portal_document_count(self):
        for partner in self:
            docs = self.env['due.diligence.document'].search([
                ('partner_id', '=', partner.id)
            ])
            partner.portal_due_diligence_document_count = len(docs)
            partner.portal_due_diligence_verified_count = len(docs.filtered(lambda d: d.verified))
            partner.portal_due_diligence_pending_count = len(docs.filtered(lambda d: d.state == 'submitted'))
            partner.portal_due_diligence_rejected_count = len(docs.filtered(lambda d: d.state == 'rejected'))

    def action_open_portal_due_diligence(self):
        """Open portal due diligence for partner"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': '/my/due_diligence',
            'target': 'self',
        }