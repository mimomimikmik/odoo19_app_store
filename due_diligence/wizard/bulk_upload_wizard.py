from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
import base64
import logging
from datetime import datetime

_logger = logging.getLogger(__name__)


class BulkUploadWizard(models.TransientModel):
    _name = 'bulk.upload.wizard'
    _description = 'Bulk Upload Documents'

    # === SELECTION ===
    partner_ids = fields.Many2many(
        'res.partner',
        string='Customers',
        required=True,
        help='Select customers to upload documents for'
    )
    document_type_id = fields.Many2one(
        'due.diligence.document.type',
        string='Document Type',
        required=True,
        help='Select document type to upload'
    )
    # ✅ BARU: Support multiple file upload dengan drag & drop
    upload_method = fields.Selection([
        ('zip', 'Upload ZIP File'),
        ('multiple', 'Upload Multiple Files (Drag & Drop)'),
    ], string='Upload Method', default='zip', required=True)
    
    document_files = fields.Binary(
        string='Documents',
        attachment=True,
        help='Upload multiple documents (ZIP file or individual files)'
    )
    filename = fields.Char(
        string='Filename'
    )
    # ✅ BARU: Untuk multiple files
    file_ids = fields.One2many(
        'bulk.upload.file',
        'wizard_id',
        string='Uploaded Files'
    )
    is_required = fields.Boolean(
        string='Required',
        default=True,
        help='Mark these documents as required'
    )
    document_number = fields.Char(
        string='Document Number',
        help='Document number for all uploaded documents (optional)'
    )
    issue_date = fields.Date(
        string='Issue Date',
        help='Issue date for all uploaded documents (optional)'
    )
    expiry_date = fields.Date(
        string='Expiry Date',
        help='Expiry date for all uploaded documents (optional)'
    )
    issued_by = fields.Char(
        string='Issued By',
        help='Issuing authority for all uploaded documents (optional)'
    )
    notes = fields.Text(
        string='Notes',
        help='Additional notes for all uploaded documents'
    )
    auto_submit = fields.Boolean(
        string='Auto Submit',
        default=True,
        help='Automatically submit documents after upload'
    )

    # === STATISTICS ===
    total_customers = fields.Integer(
        string='Total Customers',
        compute='_compute_stats'
    )
    total_documents = fields.Integer(
        string='Total Documents to Create',
        compute='_compute_stats'
    )

    # ✅ BARU: Upload progress
    uploaded_count = fields.Integer(
        string='Uploaded',
        compute='_compute_upload_stats'
    )
    total_files = fields.Integer(
        string='Total Files',
        compute='_compute_upload_stats'
    )

    @api.depends('partner_ids', 'document_files', 'file_ids')
    def _compute_stats(self):
        for wizard in self:
            wizard.total_customers = len(wizard.partner_ids)
            if wizard.upload_method == 'zip':
                wizard.total_documents = len(wizard.partner_ids)
            else:
                wizard.total_documents = len(wizard.file_ids)

    @api.depends('file_ids', 'file_ids.file_data')
    def _compute_upload_stats(self):
        for wizard in self:
            wizard.total_files = len(wizard.file_ids)
            wizard.uploaded_count = len(wizard.file_ids.filtered(lambda f: f.file_data))

    @api.onchange('document_type_id')
    def _onchange_document_type(self):
        if self.document_type_id:
            self.is_required = self.document_type_id.is_required

    @api.onchange('upload_method')
    def _onchange_upload_method(self):
        """Clear files when switching method"""
        self.document_files = False
        self.filename = False
        self.file_ids = False

    # ✅ TAMBAHKAN METHOD INI DI SINI (di dalam class BulkUploadWizard)
    def action_add_file(self, file_data):
        """Add file to wizard via drag & drop - dipanggil dari JavaScript"""
        self.ensure_one()
        
        vals = {
            'wizard_id': self.id,
            'filename': filename,
            'file_data': file_data.get('file_data'),
            'file_size': file_data.get('file_size', 0),
        }
        
        file = self.env['bulk.upload.file'].create(vals)
        return file.id

    def _notify_user(self, message, type='success'):
        """Send notification to user using bus"""
        try:
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                'simple_notification',
                {
                    'title': 'Bulk Upload' if type == 'success' else 'Bulk Upload Error',
                    'message': message,
                    'type': type,
                    'sticky': False,
                }
            )
        except Exception:
            try:
                self.env.user.notify_info(message)
            except Exception:
                pass

    def action_upload(self):
        """Process bulk upload"""
        self.ensure_one()

        if not self.partner_ids:
            raise ValidationError(_('Please select at least one customer.'))

        if not self.document_type_id:
            raise ValidationError(_('Please select a document type.'))

        created_count = 0
        errors = []
        started_count = 0

        if self.upload_method == 'zip':
            # === PROSES ZIP ===
            if not self.document_files:
                raise ValidationError(_('Please upload document files (ZIP format).'))

            try:
                import zipfile
                from io import BytesIO

                zip_data = base64.b64decode(self.document_files)
                zip_file = zipfile.ZipFile(BytesIO(zip_data))

                file_list = [f for f in zip_file.namelist() if not f.endswith('/')]
                
                if not file_list:
                    raise ValidationError(_('ZIP file is empty.'))

                if len(file_list) != len(self.partner_ids):
                    raise ValidationError(_(
                        'Number of files in ZIP (%s) does not match number of customers (%s). '
                        'Please ensure each customer has one file.'
                    ) % (len(file_list), len(self.partner_ids)))

                for idx, partner in enumerate(self.partner_ids):
                    try:
                        if idx < len(file_list):
                            filename = file_list[idx]
                            file_data = zip_file.read(filename)
                            
                            doc_vals = {
                                'partner_id': partner.id,
                                'document_type_id': self.document_type_id.id,
                                'name': f"{self.document_type_id.name} - {partner.name}",
                                'document_file': base64.b64encode(file_data),
                                'filename': filename,
                                'is_required': self.is_required,
                                'document_number': self.document_number,
                                'issue_date': self.issue_date,
                                'expiry_date': self.expiry_date,
                                'issued_by': self.issued_by,
                                'notes': self.notes,
                                'company_id': self.env.company.id,
                            }
                            
                            doc = self.env['due.diligence.document'].create(doc_vals)
                            created_count += 1

                            if self.auto_submit:
                                doc.action_submit()

                            if partner.due_diligence_status == 'not_started':
                                partner.due_diligence_status = 'in_progress'
                                started_count += 1

                    except Exception as e:
                        errors.append(f"Customer {partner.name}: {str(e)}")

            except zipfile.BadZipFile:
                raise ValidationError(_('Invalid ZIP file. Please ensure the file is a valid ZIP archive.'))
            except Exception as e:
                raise ValidationError(_('Error processing ZIP file: %s') % str(e))

        else:
            # === PROSES MULTIPLE FILES (Drag & Drop) ===
            files_to_process = self.file_ids.filtered(lambda f: f.file_data)
            
            if not files_to_process:
                raise ValidationError(_('Please upload at least one file.'))

            if len(files_to_process) != len(self.partner_ids):
                raise ValidationError(_(
                    'Number of files (%s) does not match number of customers (%s).'
                ) % (len(files_to_process), len(self.partner_ids)))

            for idx, partner in enumerate(self.partner_ids):
                try:
                    if idx < len(files_to_process):
                        file_line = files_to_process[idx]
                        
                        doc_vals = {
                            'partner_id': partner.id,
                            'document_type_id': self.document_type_id.id,
                            'name': f"{self.document_type_id.name} - {partner.name}",
                            'document_file': file_line.file_data,
                            'filename': file_line.filename,
                            'is_required': self.is_required,
                            'document_number': file_line.document_number or self.document_number,
                            'issue_date': file_line.issue_date or self.issue_date,
                            'expiry_date': file_line.expiry_date or self.expiry_date,
                            'issued_by': file_line.issued_by or self.issued_by,
                            'notes': file_line.notes or self.notes,
                            'company_id': self.env.company.id,
                        }
                        
                        doc = self.env['due.diligence.document'].create(doc_vals)
                        created_count += 1

                        if self.auto_submit:
                            doc.action_submit()

                        if partner.due_diligence_status == 'not_started':
                            partner.due_diligence_status = 'in_progress'
                            started_count += 1

                except Exception as e:
                    errors.append(f"Customer {partner.name}: {str(e)}")

        # === NOTIFIKASI ===
        status_message = ""
        if started_count > 0:
            status_message = _(
                '\n\n{} customers were automatically moved from "Not Started" to "In Progress".'
            ).format(started_count)

        if errors:
            error_msg = _(
                'Upload completed with some errors:\n\n%s\n\n'
                'Successfully created %s documents.%s'
            ) % ('\n'.join(errors), created_count, status_message)
            self._notify_user(error_msg, 'warning')
        else:
            success_msg = _(
                'Successfully uploaded and created %s documents for %s customers.%s'
            ) % (created_count, len(self.partner_ids), status_message)
            self._notify_user(success_msg, 'success')

        return {'type': 'ir.actions.act_window_close'}

    def action_upload_individual(self):
        """Upload individual files (one by one)"""
        self.ensure_one()

        if not self.partner_ids:
            raise ValidationError(_('Please select at least one customer.'))

        if not self.document_type_id:
            raise ValidationError(_('Please select a document type.'))

        # Return form for individual upload
        return {
            'type': 'ir.actions.act_window',
            'name': 'Upload Individual Documents',
            'res_model': 'bulk.upload.individual.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_partner_ids': self.partner_ids.ids,
                'default_document_type_id': self.document_type_id.id,
                'default_is_required': self.is_required,
                'default_auto_submit': self.auto_submit,
            }
        }


class BulkUploadFile(models.TransientModel):
    _name = 'bulk.upload.file'
    _description = 'Bulk Upload File'
    _order = 'sequence, id'

    wizard_id = fields.Many2one(
        'bulk.upload.wizard',
        string='Wizard',
        ondelete='cascade'
    )
    sequence = fields.Integer(
        string='Sequence',
        default=10
    )
    filename = fields.Char(
        string='Filename',
        help='Name of the uploaded file'
    )
    file_data = fields.Binary(
        string='File',
        attachment=True,
        help='Upload file here'
    )
    file_size = fields.Integer(
        string='File Size',
        compute='_compute_file_size'
    )
    file_size_display = fields.Char(
        string='File Size Display',
        compute='_compute_file_size'
    )
    
    # Optional per-file fields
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
    notes = fields.Text(
        string='Notes'
    )

    def _compute_file_size(self):
        for record in self:
            if record.file_data:
                size_bytes = len(record.file_data) if record.file_data else 0
                record.file_size = size_bytes
                if size_bytes < 1024:
                    record.file_size_display = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    record.file_size_display = f"{size_bytes / 1024:.1f} KB"
                else:
                    record.file_size_display = f"{size_bytes / (1024 * 1024):.1f} MB"
            else:
                record.file_size = 0
                record.file_size_display = '0 B'

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to auto-generate filename if not provided"""
        for vals in vals_list:
            if vals.get('file_data') and not vals.get('filename'):
                # Generate filename from timestamp
                timestamp = fields.Datetime.now().strftime('%Y%m%d_%H%M%S')
                vals['filename'] = f"document_{timestamp}.pdf"
        return super().create(vals_list)


class BulkUploadIndividualWizard(models.TransientModel):
    _name = 'bulk.upload.individual.wizard'
    _description = 'Bulk Upload Individual Documents'

    partner_ids = fields.Many2many(
        'res.partner',
        string='Customers',
        required=True
    )
    document_type_id = fields.Many2one(
        'due.diligence.document.type',
        string='Document Type',
        required=True
    )
    is_required = fields.Boolean(
        string='Required',
        default=True
    )
    auto_submit = fields.Boolean(
        string='Auto Submit',
        default=True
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
    notes = fields.Text(
        string='Notes'
    )

    # Document lines (One2many)
    document_line_ids = fields.One2many(
        'bulk.upload.individual.line',
        'wizard_id',
        string='Documents'
    )

    def _notify_user(self, message, type='success'):
        """Send notification to user using bus"""
        try:
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                'simple_notification',
                {
                    'title': 'Bulk Upload' if type == 'success' else 'Bulk Upload Error',
                    'message': message,
                    'type': type,
                    'sticky': False,
                }
            )
        except Exception:
            pass

    @api.onchange('partner_ids')
    def _onchange_partner_ids(self):
        """Create document lines for each partner"""
        if self.partner_ids:
            lines = []
            for partner in self.partner_ids:
                lines.append((0, 0, {
                    'partner_id': partner.id,
                    'partner_name': partner.name,
                }))
            self.document_line_ids = lines

    def action_upload(self):
        """Process individual uploads"""
        self.ensure_one()

        created_count = 0
        errors = []

        for line in self.document_line_ids:
            if not line.document_file:
                continue

            try:
                doc_vals = {
                    'partner_id': line.partner_id.id,
                    'document_type_id': self.document_type_id.id,
                    'name': f"{self.document_type_id.name} - {line.partner_id.name}",
                    'document_file': line.document_file,
                    'filename': line.filename,
                    'is_required': self.is_required,
                    'document_number': self.document_number or line.document_number,
                    'issue_date': self.issue_date or line.issue_date,
                    'expiry_date': self.expiry_date or line.expiry_date,
                    'issued_by': self.issued_by or line.issued_by,
                    'notes': self.notes or line.notes,
                    'company_id': self.env.company.id,
                }

                doc = self.env['due.diligence.document'].create(doc_vals)
                created_count += 1

                if self.auto_submit:
                    doc.action_submit()

                if line.partner_id.due_diligence_status == 'not_started':
                    line.partner_id.due_diligence_status = 'in_progress'

            except Exception as e:
                errors.append(f"{line.partner_id.name}: {str(e)}")

        if errors:
            error_msg = _(
                'Upload completed with some errors:\n\n%s\n\n'
                'Successfully created %s documents.'
            ) % ('\n'.join(errors), created_count)
            self._notify_user(error_msg, 'warning')
        else:
            self._notify_user(_(
                'Successfully uploaded %s documents.'
            ) % created_count, 'success')

        return {'type': 'ir.actions.act_window_close'}


class BulkUploadIndividualLine(models.TransientModel):
    _name = 'bulk.upload.individual.line'
    _description = 'Bulk Upload Individual Document Line'

    wizard_id = fields.Many2one(
        'bulk.upload.individual.wizard',
        string='Wizard',
        ondelete='cascade'
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True
    )
    partner_name = fields.Char(
        string='Customer Name',
        related='partner_id.name',
        store=True
    )
    document_file = fields.Binary(
        string='Document File',
        attachment=True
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
    notes = fields.Text(
        string='Notes'
    )