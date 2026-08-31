from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
import secrets
from datetime import datetime, timedelta


class DueDiligencePublicUpload(models.Model):
    _name = 'due.diligence.public.upload'
    _description = 'Due Diligence Public Upload'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date DESC'

    name = fields.Char('Reference', required=True, default=lambda self: _('New'))
    # === TOKEN INFO ===
    token = fields.Char(
        string='Token',
        required=True,
        copy=False,
        default=lambda self: self._generate_token()
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True,
        help='Customer who will upload documents'
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )

    # === STATUS ===
    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'Sent to Customer'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('expired', 'Expired'),
    ], string='Status', default='draft', tracking=True)

    # === TIMING ===
    expiry_date = fields.Datetime(
        string='Expiry Date',
        default=lambda self: datetime.now() + timedelta(days=7),
        help='Link expiry date (default: 7 days)'
    )
    last_accessed = fields.Datetime(
        string='Last Accessed'
    )
    access_count = fields.Integer(
        string='Access Count',
        default=0
    )

    # === DOCUMENTS ===
    document_ids = fields.One2many(
        'due.diligence.public.upload.document',
        'upload_id',
        string='Documents'
    )
    document_count = fields.Integer(
        string='Document Count',
        compute='_compute_document_count'
    )
    uploaded_count = fields.Integer(
        string='Uploaded Count',
        compute='_compute_document_count'
    )

    # === MESSAGE ===
    message = fields.Text(
        string='Message to Customer',
        help='Custom message displayed to customer'
    )
    internal_notes = fields.Text(
        string='Internal Notes'
    )

    @api.depends('document_ids', 'document_ids.document_file')
    def _compute_document_count(self):
        for record in self:
            record.document_count = len(record.document_ids)
            record.uploaded_count = len(record.document_ids.filtered(lambda d: d.document_file))

    def _generate_token(self):
        """Generate unique token"""
        return secrets.token_urlsafe(32)

    def action_send_to_customer(self):
        """Send upload link to customer via email"""
        self.ensure_one()
        
        if not self.partner_id.email:
            raise ValidationError(_('Customer has no email address.'))
        
        # Set status
        self.state = 'sent'
        
        # Send email
        template = self.env.ref('due_diligence.mail_template_public_upload_link', raise_if_not_found=False)
        if template:
            template.send_mail(self.id, force_send=True)
        
        # Create activity
        self.activity_schedule(
            'mail.mail_activity_data_todo',
            summary=f'Public upload link sent to {self.partner_id.name}',
            user_id=self.env.user.id,
            note=f'Link: /due-diligence/upload/{self.token}'
        )
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Public Upload',
            'res_model': 'due.diligence.public.upload',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def get_upload_url(self):
        """Get public upload URL"""
        self.ensure_one()
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/due-diligence/upload/{self.token}"


class DueDiligencePublicUploadDocument(models.Model):
    _name = 'due.diligence.public.upload.document'
    _description = 'Due Diligence Public Upload Document'

    upload_id = fields.Many2one(
        'due.diligence.public.upload',
        string='Upload',
        required=True,
        ondelete='cascade'
    )
    document_type_id = fields.Many2one(
        'due.diligence.document.type',
        string='Document Type',
        required=True
    )
    document_type_name = fields.Char(
        string='Document Type Name',
        related='document_type_id.name'
    )
    is_required = fields.Boolean(
        string='Required',
        related='document_type_id.is_required'
    )
    name = fields.Char(
        string='Document Name',
        default=lambda self: self._get_default_name()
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
    document_file = fields.Binary(
        string='Document File',
        attachment=True
    )
    filename = fields.Char(
        string='Filename'
    )
    uploaded_by = fields.Many2one(
        'res.partner',
        string='Uploaded By'
    )
    uploaded_date = fields.Datetime(
        string='Uploaded Date'
    )
    notes = fields.Text(
        string='Notes'
    )

    def _get_default_name(self):
        if self.document_type_id:
            return f"{self.document_type_id.name} - New Document"
        return 'New Document'