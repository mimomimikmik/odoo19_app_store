from odoo import fields, models, api
from odoo.exceptions import UserError, ValidationError
from odoo.tools.translate import _


class DocumentVersionRestoreWizard(models.TransientModel):
    _name = 'document.version.restore.wizard'
    _description = 'Document Version Restore Wizard'

    document_id = fields.Many2one(
        'due.diligence.document',
        string='Document',
        required=True
    )
    version_id = fields.Many2one(
        'due.diligence.document.version',
        string='Version to Restore',
        required=True
    )
    version_number = fields.Integer(
        string='Version Number',
        related='version_id.version_number'
    )
    version_display = fields.Char(
        string='Version',
        related='version_id.version_display'
    )
    restore_reason = fields.Text(
        string='Restore Reason',
        required=True,
        help='Reason for restoring this version'
    )
    note = fields.Text(
        string='Additional Note'
    )

    @api.onchange('version_id')
    def _onchange_version_id(self):
        if self.version_id:
            self.version_number = self.version_id.version_number

    def action_restore(self):
        """Restore selected version"""
        self.ensure_one()
        
        if not self.restore_reason:
            raise ValidationError(_('Please provide a reason for restoring this version.'))
        
        document = self.document_id
        version = self.version_id
        
        # Check if user has manager access
        if not self.env.user.has_group('due_diligence.group_due_diligence_manager'):
            raise UserError(_('Only Due Diligence Managers can restore document versions.'))
        
        # Restore document data from version
        document.write({
            'name': version.name,
            'document_file': version.document_file,
            'filename': version.filename,
            'document_number': version.document_number,
            'issue_date': version.issue_date,
            'expiry_date': version.expiry_date,
            'issued_by': version.issued_by,
            'description': version.description,
            'notes': version.notes,
            'state': 'draft',
            'verified': False,
            'verified_date': False,
            'verified_user_id': False,
            'rejection_reason': False,
            'version_note': f"Restored from version {version.version_number}. Reason: {self.restore_reason}"
        })
        
        # Create new version from restored data
        new_version = document._create_version_from_current(
            f"Restored from version {version.version_number}. {self.restore_reason}"
        )
        
        # Log activity
        document.activity_schedule(
            'mail.mail_activity_data_todo',
            summary=f'Document version {version.version_number} restored to v{new_version.version_number}',
            user_id=self.env.user.id,
            note=f"Restore reason: {self.restore_reason}\n\nAdditional notes: {self.note or 'N/A'}"
        )
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Document',
            'res_model': 'due.diligence.document',
            'res_id': document.id,
            'view_mode': 'form',
            'views': [(False, 'form')],  # ✅ TAMBAHKAN
            'target': 'current',
        }

    def action_cancel(self):
        """Cancel restore wizard"""
        return {'type': 'ir.actions.act_window_close'}