from odoo import fields, models, api
from odoo.exceptions import ValidationError, UserError
from odoo.tools.translate import _
import logging

_logger = logging.getLogger(__name__)

class DueDiligenceDocument(models.Model):
    _name = 'due.diligence.document'
    _description = 'Due Diligence Document'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'partner_id, document_type_id, create_date DESC'

    partner_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True,
        ondelete='cascade'
    )
    document_type_id = fields.Many2one(
        'due.diligence.document.type',
        string='Document Type',
        required=True
    )
    document_type_code = fields.Char(
        string='Document Type Code',
        related='document_type_id.code',
        store=True
    )
    name = fields.Char(
        string='Document Name',
        required=True,
        default=lambda self: self._get_default_name()
    )
    description = fields.Text(
        string='Description'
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
    expiry_date = fields.Date(
        string='Expiry Date'
    )
    issue_date = fields.Date(
        string='Issue Date'
    )
    issued_by = fields.Char(
        string='Issued By'
    )
    verified = fields.Boolean(
        string='Verified',
        default=False,
        tracking=True
    )
    verified_date = fields.Date(
        string='Verified Date'
    )
    verified_user_id = fields.Many2one(
        'res.users',
        string='Verified By',
        default=lambda self: self.env.user
    )
    rejection_reason = fields.Text(
        string='Rejection Reason'
    )
    is_required = fields.Boolean(
        string='Required',
        compute='_compute_is_required',
        store=True
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('verified', 'Verified'),
            ('rejected', 'Rejected'),
            ('expired', 'Expired'),
        ],
        string='Status',
        default='draft',
        tracking=True
    )
    notes = fields.Text(
        string='Notes',
        help='Additional notes about the document'
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )

    # === BEGIN VERSIONING ===
    version_ids = fields.One2many(
        'due.diligence.document.version',
        'document_id',
        string='Versions'
    )
    active_version_id = fields.Many2one(
        'due.diligence.document.version',
        string='Active Version',
        compute='_compute_active_version',
        store=True
    )
    version_number = fields.Integer(
        string='Current Version',
        compute='_compute_active_version',
        store=True,
        default=1
    )
    version_count = fields.Integer(
        string='Version Count',
        compute='_compute_active_version',
        store=True
    )
    last_upload_date = fields.Datetime(
        string='Last Upload Date',
        compute='_compute_active_version',
        store=True
    )
    last_upload_by = fields.Many2one(
        'res.users',
        string='Last Upload By',
        compute='_compute_active_version',
        store=True
    )
    version_note = fields.Text(
        string='Version Note',
        help='Note about changes in this version'
    )
    submitted_date = fields.Datetime(
        string='Submitted Date',
        help='Date when document was submitted for verification'
    )

    # ✅ TAMBAHKAN ACCESS TOKEN
    access_token = fields.Char(
        string='Access Token',
        copy=False,
        default=lambda self: self._generate_access_token(),
        help='Token for public access without login'
    )

    # === NEW FIELDS ===
    category_id = fields.Many2one(
        'due.diligence.document.category',
        string='Category',
        related='document_type_id.category_id',
        store=True
    )
    category_icon = fields.Char(
        string='Category Icon',
        related='document_type_id.category_icon',
        store=True
    )
    category_color = fields.Integer(
        string='Category Color',
        related='document_type_id.category_color',
        store=True
    )

    @api.constrains('expiry_date')
    def _check_expiry_date(self):
        """Validate that document is not expired"""
        for record in self:
            if record.expiry_date and record.expiry_date < fields.Date.today():
                raise ValidationError(_("Document %s has expired on %s!") % (
                    record.name, record.expiry_date
                ))

    def _generate_access_token(self):
        """Generate unique access token"""
        import secrets
        return secrets.token_urlsafe(32)
    
    def get_portal_url(self, suffix=None, report_type=None):
        """Get portal URL with access token"""
        self.ensure_one()
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        url = f"{base_url}/my/due_diligence/{self.id}"
        if self.access_token:
            url += f"?access_token={self.access_token}"
        return url

    def action_send_portal_link(self):
        """Send portal link to customer via email"""
        self.ensure_one()
        
        if not self.partner_id.email:
            raise UserError(_('Customer has no email address.'))
        
        # Generate token if not exists
        if not self.access_token:
            self.access_token = self._generate_access_token()
        
        # Get template
        template = self.env.ref('due_diligence.mail_template_portal_link', raise_if_not_found=False)
        if template:
            template.send_mail(self.id, force_send=True)
            self.message_post(
                body=_('Portal link sent to customer: %s') % self.partner_id.email,
                author_id=self.env.user.id
            )
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Portal Link',
            'res_model': 'due.diligence.document',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.depends('version_ids', 'version_ids.is_active')
    def _compute_active_version(self):
        for doc in self:
            active_version = doc.version_ids.filtered(lambda v: v.is_active)
            if active_version:
                doc.active_version_id = active_version.id
                doc.version_number = active_version.version_number
                doc.last_upload_date = active_version.uploaded_date
                doc.last_upload_by = active_version.uploaded_by.id
            else:
                doc.active_version_id = False
                doc.version_number = 1
                doc.last_upload_date = False
                doc.last_upload_by = False
            doc.version_count = len(doc.version_ids)

    # === END VERSIONING ===


    @api.depends('document_type_id')
    def _compute_is_required(self):
        for doc in self:
            doc.is_required = doc.document_type_id.is_required if doc.document_type_id else False

    def _get_default_name(self):
        if self.document_type_id:
            return self.document_type_id.name
        return 'New Document'

    @api.constrains('document_number')
    def _check_document_number(self):
        """Check for duplicate document numbers for the same partner"""
        for doc in self:
            if doc.document_number:
                duplicate = self.search([
                    ('partner_id', '=', doc.partner_id.id),
                    ('document_number', '=', doc.document_number),
                    ('id', '!=', doc.id),
                    ('document_type_id', '=', doc.document_type_id.id)
                ])
                if duplicate:
                    raise ValidationError(
                        f'Document number "{doc.document_number}" already exists for this partner.'
                    )

    def _check_manager_access(self):
        """Check if current user has manager access"""
        if not self.env.user.has_group('due_diligence.group_due_diligence_manager'):
            raise UserError(_(
                'Only Due Diligence Managers can perform this action.\n'
                'Please contact your system administrator.'
            ))

    def action_verify(self):
        """Verify the document - ONLY MANAGER"""
        self._check_manager_access()
        self.ensure_one()

        self.write({
            'verified': True,
            'verified_date': fields.Date.today(),
            'verified_user_id': self.env.user.id,
            'state': 'verified'
        })

        # Update active version status
        active_version = self.version_ids.filtered(lambda v: v.is_active)
        if active_version:
            active_version.write({
                'is_active': True,
            })

        # ✅ PERBAIKAN: Hitung ulang status partner
        partner = self.partner_id
        self._update_partner_due_diligence_status(partner)

    def action_reject(self):
        """Reject the document - ONLY MANAGER"""
        self.ensure_one()
        self.write({
            'verified': False,
            'state': 'rejected'
        })
        
        # ✅ PERBAIKAN: Hitung ulang status partner
        partner = self.partner_id
        self._update_partner_due_diligence_status(partner)

    def _update_partner_due_diligence_status(self, partner):
        """Update partner due diligence status based on all documents"""
        all_docs = partner.due_diligence_document_ids
        required_docs = all_docs.filtered(lambda d: d.is_required)
        
        # Jika tidak ada required documents
        if not required_docs:
            partner.due_diligence_status = 'not_started'
            partner.due_diligence_completed = False
            return
        
        # Cek status dokumen
        verified_docs = required_docs.filtered(lambda d: d.verified)
        rejected_docs = required_docs.filtered(lambda d: d.state == 'rejected')
        submitted_docs = required_docs.filtered(lambda d: d.state == 'submitted')
        draft_docs = required_docs.filtered(lambda d: d.state == 'draft')
        
        # Logika penentuan status:
        if all(d.verified for d in required_docs):
            # Semua required documents terverifikasi
            partner.due_diligence_status = 'completed'
            partner.due_diligence_completed = True
            partner.due_diligence_date = fields.Date.today()
            partner.due_diligence_user_id = self.env.user.id
        elif rejected_docs:
            # Ada dokumen yang ditolak
            partner.due_diligence_status = 'rejected'
            partner.due_diligence_completed = False
        elif submitted_docs or verified_docs:
            # Ada yang sudah di-submit atau terverifikasi
            partner.due_diligence_status = 'in_progress'
            partner.due_diligence_completed = False
        elif draft_docs:
            # Hanya draft
            partner.due_diligence_status = 'in_progress'
            partner.due_diligence_completed = False
        else:
            partner.due_diligence_status = 'not_started'
            partner.due_diligence_completed = False

    def action_submit(self):
        """Submit the document for review"""
        self.ensure_one()

        # Portal user (customer) bisa submit dokumen mereka sendiri
        is_portal_user = self.env.user.has_group('base.group_portal')
        
        if is_portal_user:
            # Portal user: hanya bisa submit dokumen milik sendiri
            if self.partner_id.id != self.env.user.partner_id.id:
                raise UserError(_('You can only submit your own documents.'))
        else:
            # Internal user: harus punya grup due_diligence
            if not (self.env.user.has_group('due_diligence.group_due_diligence_user') or 
                    self.env.user.has_group('due_diligence.group_due_diligence_manager')):
                raise UserError(_('You do not have permission to submit documents.'))

        # Create version before submit if file exists
        if self.document_file and self.state == 'draft':
            version_note = self.version_note or f'Version {self.version_number + 1 if self.version_count > 0 else 1}'
            self._create_version_from_current(version_note)

        self.state = 'submitted'
        self.submitted_date = fields.Datetime.now()
        
        self.message_post(
            body=_('Document submitted for verification by %s') % self.env.user.name,
            message_type='comment'
        )

    def action_reset_to_draft(self):
        """Reset document to draft state - ONLY MANAGER"""
        self._check_manager_access()  # ✅ Cek akses manager
        self.ensure_one()
        self.write({
            'state': 'draft',
            'verified': False,
            'verified_date': False,
            'verified_user_id': False,
            'rejection_reason': False
        })

    def action_send_reminder(self):
        """Send a reminder email about the pending document - ANY USER"""
        self.ensure_one()

        if not (self.env.user.has_group('due_diligence.group_due_diligence_user') or 
                self.env.user.has_group('due_diligence.group_due_diligence_manager')):
            raise UserError(_('You do not have permission to send reminders.'))

        # Pilih template berdasarkan status
        template = None
        mail_vals = {}

        # Pilih template berdasarkan status dan kondisi
        if self.state == 'expired' or (self.expiry_date and self.expiry_date < fields.Date.today()):
            # Dokumen kadaluarsa
            template = self.env.ref('due_diligence.mail_template_document_expiry_reminder', raise_if_not_found=False)
        elif self.state == 'submitted':
            # ✅ Dokumen pending verifikasi - kirim ke SEMUA Manager
            # Cari semua user dengan group Due Diligence / Manager
            manager_group = self.env.ref('due_diligence.group_due_diligence_manager')

            # ✅ PERBAIKAN: Filter hanya user yang memiliki email
            manager_users = manager_group.user_ids.filtered(lambda u: u.email and u.email != False)
            manager_emails = ','.join(manager_users.mapped('email'))
            # manager_emails = ','.join(manager_group.user_ids.mapped('email'))
            
            if not manager_emails:
                raise UserError(_('No manager email found. Please configure manager email addresses.'))
            
            # Gunakan template URGENT untuk manager
            template = self.env.ref('due_diligence.mail_template_document_pending_verification_manager', raise_if_not_found=False)
            mail_vals = { 'email_to': manager_emails, }
        else:
            # Default: reminder upload
            template = self.env.ref('due_diligence.mail_template_document_reminder', raise_if_not_found=False)

        if template:
            # Kirim email
            template.send_mail(self.id, force_send=True, email_values=mail_vals)


    def action_send_expiry_reminder(self):
        """Send expiry reminder email"""
        self.ensure_one()
        template = self.env.ref('due_diligence.mail_template_document_expiry_reminder', raise_if_not_found=False)
        if template:
            template.send_mail(self.id, force_send=True)


    def action_send_verification_reminder(self):
        """Send verification reminder to manager"""
        self.ensure_one()

        # ✅ Cek akses
        if not (self.env.user.has_group('due_diligence.group_due_diligence_user') or 
                self.env.user.has_group('due_diligence.group_due_diligence_manager')):
            raise UserError(_('You do not have permission to send reminders.'))

        # ✅ Pastikan dokumen berstatus submitted
        if self.state != 'submitted':
            raise UserError(_('This document is not waiting for verification.'))

        # ✅ Cari semua user dengan group Due Diligence / Manager
        manager_group = self.env.ref('due_diligence.group_due_diligence_manager')

        # ✅ PERBAIKAN: Filter hanya user yang memiliki email
        manager_users = manager_group.user_ids.filtered(lambda u: u.email and u.email != False)  # ✅ user_ids
        manager_emails = ','.join(manager_users.mapped('email'))

        _logger.warning('>>>>> Manager emails %r',manager_emails)

        if not manager_emails:
            raise UserError(_('No manager with email found. Please configure manager email addresses.'))

        # ✅ Kirim email ke verifikator    
        template = self.env.ref('due_diligence.mail_template_document_pending_verification', raise_if_not_found=False)

        if template:
            # ✅ KIRIM EMAIL DENGAN EMAIL_VALUES
            template.send_mail(
                self.id,
                force_send=True,
                email_values={
                    'email_to': manager_emails,  # ✅ Ini yang benar!
                }
            )

    @api.model
    def _check_expired_documents(self):
        """Check for expired documents and update their status"""
        expired_docs = self.search([
            ('expiry_date', '!=', False),
            ('expiry_date', '<', fields.Date.today()),
            ('state', 'in', ['verified', 'submitted'])
        ])
        expired_docs.write({'state': 'expired'})
        return expired_docs


    @api.model
    def _cron_send_expiry_reminders(self):
        """Cron job untuk kirim reminder dokumen yang akan kadaluarsa"""
        # Cari dokumen yang akan kadaluarsa dalam 30 hari
        target_date = fields.Date.today() + timedelta(days=30)
        expiring_docs = self.search([
            ('expiry_date', '<=', target_date),
            ('expiry_date', '>=', fields.Date.today()),
            ('state', 'in', ['verified', 'submitted'])
        ])
        for doc in expiring_docs:
            doc.action_send_expiry_reminder()

    # ----------- #
    def action_upload_new_version(self):
        """Upload a new version of this document"""
        self.ensure_one()
        
        # Cek akses
        if not (self.env.user.has_group('due_diligence.group_due_diligence_user') or 
                self.env.user.has_group('due_diligence.group_due_diligence_manager')):
            raise ValidationError('You do not have permission to upload document versions.')
        
        # Reset status before upload
        self.write({
            'state': 'draft',
            'verified': False,
            'verified_date': False,
            'verified_user_id': False,
            'rejection_reason': False
        })
        
        # Return form view for editing
        return {
            'type': 'ir.actions.act_window',
            'name': f'Upload New Version - {self.name}',
            'res_model': 'due.diligence.document',
            'res_id': self.id,
            'view_mode': 'form',  # ✅ PASTIKAN ini ada
            'views': [(False, 'form')],  # ✅ TAMBAHKAN ini
            'target': 'current',
        }

    def _create_version_from_current(self, version_note=False):
        """Create version record from current document state"""
        self.ensure_one()
        version_model = self.env['due.diligence.document.version']
        return version_model.create_from_document(self, version_note)

    def action_view_history(self):
        """View version history"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Version History - {self.name}',
            'res_model': 'due.diligence.document.version',
            'view_mode': 'list,form',
            'domain': [('document_id', '=', self.id)],
            'context': {
                'default_document_id': self.id,
                'search_default_document_id': self.id,
            },
            'target': 'current',
        }
    # ----------- #

    def open_document_form(self):
        """Open document form view - ANY USER"""
        self.ensure_one()
        
        # Cek akses (user atau manager)
        if not (self.env.user.has_group('due_diligence.group_due_diligence_user') or 
                self.env.user.has_group('due_diligence.group_due_diligence_manager')):
            raise UserError(_('You do not have permission to view this document.'))
        
        return {
            'type': 'ir.actions.act_window',
            'name': self.name,
            'res_model': 'due.diligence.document',
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
            'context': {
                'default_partner_id': self.partner_id.id,
                'default_document_type_id': self.document_type_id.id,
            }
        }