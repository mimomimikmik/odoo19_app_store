from odoo import fields, models, api
from odoo.exceptions import ValidationError


class DueDiligenceDocumentVersion(models.Model):
    _name = 'due.diligence.document.version'
    _description = 'Due Diligence Document Version'
    _order = 'create_date DESC'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # === RELATIONSHIP ===
    document_id = fields.Many2one(
        'due.diligence.document',
        string='Document',
        required=True,
        ondelete='cascade'
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customer',
        related='document_id.partner_id',
        store=True
    )
    document_type_id = fields.Many2one(
        'due.diligence.document.type',
        string='Document Type',
        related='document_id.document_type_id',
        store=True
    )

    # === VERSION INFO ===
    version_number = fields.Integer(
        string='Version',
        required=True,
        default=1,
        help='Version number of this document'
    )
    version_note = fields.Text(
        string='Version Note',
        help='Note about changes in this version'
    )

    # === DOCUMENT DATA ===
    name = fields.Char(
        string='Document Name',
        required=True
    )
    document_file = fields.Binary(
        string='Document File',
        attachment=True,
        help='Upload the document file'
    )
    filename = fields.Char(
        string='Filename'
    )
    document_number = fields.Char(
        string='Document Number'
    )
    issue_date = fields.Date(
        string='Issue Date'
    )
    expiry_date = fields.Date(
        string='Expiry Date'
    )
    issued_by = fields.Char(
        string='Issued By'
    )
    description = fields.Text(
        string='Description'
    )
    notes = fields.Text(
        string='Notes'
    )

    # === UPLOAD INFO ===
    uploaded_by = fields.Many2one(
        'res.users',
        string='Uploaded By',
        default=lambda self: self.env.user
    )
    uploaded_date = fields.Datetime(
        string='Uploaded Date',
        default=fields.Datetime.now
    )

    # === STATUS ===
    is_active = fields.Boolean(
        string='Is Active Version',
        default=False,
        help='Indicates if this is the current active version'
    )
    is_archived = fields.Boolean(
        string='Is Archived',
        default=False,
        help='Indicates if this version is archived'
    )

    # === COMPUTED FIELDS ===
    version_display = fields.Char(
        string='Version Display',
        compute='_compute_version_display',
        store=True
    )
    file_size = fields.Integer(
        string='File Size',
        compute='_compute_file_size'
    )
    file_size_display = fields.Char(
        string='File Size Display',
        compute='_compute_file_size'
    )

    @api.depends('version_number', 'uploaded_date', 'uploaded_by')
    def _compute_version_display(self):
        for record in self:
            date_str = fields.Datetime.to_string(record.uploaded_date)
            record.version_display = f"v{record.version_number} - {record.uploaded_by.name} - {date_str[:10]}"

    def _compute_file_size(self):
        for record in self:
            if record.document_file:
                # Perkiraan ukuran file
                file_data = record.document_file
                size_bytes = len(file_data) if file_data else 0
                record.file_size = size_bytes
                
                # Format ukuran
                if size_bytes < 1024:
                    record.file_size_display = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    record.file_size_display = f"{size_bytes / 1024:.1f} KB"
                else:
                    record.file_size_display = f"{size_bytes / (1024 * 1024):.1f} MB"
            else:
                record.file_size = 0
                record.file_size_display = '0 B'

    def action_view_document(self):
        """View document file"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'due.diligence.document.version',
            'res_id': self.id,
            'view_mode': 'form',
        }

    def action_download_file(self):
        """Download document file"""
        self.ensure_one()
        # ✅ TANPA security check, semua user bisa
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/due.diligence.document.version/{self.id}/document_file/{self.filename}',
            'target': 'self',
        }

    def action_restore_version(self):
        """Restore this version as current active version"""
        self.ensure_one()

        # ❌ CEK MANAGER ACCESS
        if not self.env.user.has_group('due_diligence.group_due_diligence_manager'):
            raise ValidationError('Only Due Diligence Managers can restore document versions.')
        
        # Buka wizard untuk restore
        return {
            'type': 'ir.actions.act_window',
            'name': 'Restore Version',
            'res_model': 'document.version.restore.wizard',
            'view_mode': 'form',
            'views': [(False, 'form')],  # ✅ TAMBAHKAN ini
            'target': 'new',
            'context': {
                'default_document_id': self.document_id.id,
                'default_version_id': self.id,
                'default_version_number': self.version_number,
            }
        }

    @api.model
    def create_from_document(self, document, version_note=False):
        """Create a version record from a document"""
        vals = {
            'document_id': document.id,
            'partner_id': document.partner_id.id,
            'document_type_id': document.document_type_id.id,
            'name': document.name,
            'document_file': document.document_file,
            'filename': document.filename,
            'document_number': document.document_number,
            'issue_date': document.issue_date,
            'expiry_date': document.expiry_date,
            'issued_by': document.issued_by,
            'description': document.description,
            'notes': document.notes,
            'uploaded_by': self.env.user.id,
            'uploaded_date': fields.Datetime.now(),
            'version_note': version_note or 'Initial upload',
        }
        
        # Hitung version number
        existing_versions = self.search([
            ('document_id', '=', document.id)
        ], order='version_number DESC', limit=1)
        
        if existing_versions:
            vals['version_number'] = existing_versions[0].version_number + 1
        else:
            vals['version_number'] = 1
        
        # Archive previous active version
        prev_active = self.search([
            ('document_id', '=', document.id),
            ('is_active', '=', True)
        ])
        if prev_active:
            prev_active.write({'is_active': False})
        
        # Set current as active
        vals['is_active'] = True
        
        return self.create(vals)