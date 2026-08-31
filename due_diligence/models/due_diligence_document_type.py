from odoo import fields, models, api


class DueDiligenceDocumentType(models.Model):
    _name = 'due.diligence.document.type'
    _description = 'Due Diligence Document Type'
    _order = 'name'

    name = fields.Char(
        string='Document Name',
        required=True,
        translate=True
    )
    code = fields.Char(
        string='Code',
        help='Unique code for the document type'
    )
    description = fields.Text(
        string='Description',
        help='Detailed description of the document type'
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )
    active = fields.Boolean(
        string='Active',
        default=True
    )
    is_required = fields.Boolean(
        string='Required',
        default=True,
        help='Indicates if this document is required for due diligence'
    )
    country_ids = fields.Many2many(
        'res.country',
        string='Applicable Countries',
        help='Countries where this document is required. Leave empty for all countries.'
    )
    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Order of document types'
    )
    document_count = fields.Integer(
        string='Document Count',
        compute='_compute_document_count'
    )

    # === NEW FIELDS ===
    category_id = fields.Many2one(
        'due.diligence.document.category',
        string='Category',
        help='Document category for grouping'
    )
    category_icon = fields.Char(
        string='Category Icon',
        related='category_id.icon',
        store=True
    )
    category_color = fields.Integer(
        string='Category Color',
        related='category_id.color',
        store=True
    )

    def _compute_document_count(self):
        for doc_type in self:
            doc_type.document_count = self.env['due.diligence.document'].search_count([
                ('document_type_id', '=', doc_type.id)
            ])

    def name_get(self):
        result = []
        for doc_type in self:
            name = doc_type.name
            if doc_type.code:
                name = f'[{doc_type.code}] {name}'
            result.append((doc_type.id, name))
        return result

    @api.model
    def _get_default_document_types(self):
        """Return default document types for new companies"""
        return [
            {'name': 'ID Card / Passport', 'code': 'ID', 'is_required': True},
            {'name': 'Tax ID / NPWP', 'code': 'TAX', 'is_required': True},
            {'name': 'Business License', 'code': 'BL', 'is_required': True},
            {'name': 'Bank Account Statement', 'code': 'BANK', 'is_required': False},
            {'name': 'Address Proof', 'code': 'ADDR', 'is_required': False},
            {'name': 'VAT Registration', 'code': 'VAT', 'is_required': False},
        ]