# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class DueDiligenceDocumentCategory(models.Model):
    _name = 'due.diligence.document.category'
    _description = 'Document Category'
    _order = 'sequence, name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Category Name',
        required=True,
        translate=True
    )
    code = fields.Char(
        string='Code',
        help='Unique code for the category (e.g., LEGAL, FINANCE, IDENTITY)'
    )
    description = fields.Text(
        string='Description',
        help='Description of this document category'
    )
    icon = fields.Char(
        string='Icon',
        default='fa-folder',
        help='FontAwesome icon class (e.g., fa-legal, fa-building, fa-money)'
    )
    color = fields.Integer(
        string='Color Index',
        default=0,
        help='Color for category badge (0-11)'
    )
    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Order of categories'
    )
    active = fields.Boolean(
        string='Active',
        default=True
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )
    
    # === RELATIONSHIPS ===
    document_type_ids = fields.One2many(
        'due.diligence.document.type',
        'category_id',
        string='Document Types'
    )
    document_type_count = fields.Integer(
        string='Document Types Count',
        compute='_compute_document_type_count'
    )
    document_count = fields.Integer(
        string='Documents Count',
        compute='_compute_document_count'
    )

    @api.depends('document_type_ids')
    def _compute_document_type_count(self):
        for category in self:
            category.document_type_count = len(category.document_type_ids)

    @api.depends('document_type_ids.document_count')
    def _compute_document_count(self):
        for category in self:
            total = 0
            for doc_type in category.document_type_ids:
                total += doc_type.document_count
            category.document_count = total

    @api.constrains('code')
    def _check_code(self):
        for category in self:
            if category.code:
                existing = self.search([
                    ('code', '=', category.code),
                    ('id', '!=', category.id)
                ])
                if existing:
                    raise ValidationError(_('Code "%s" already exists!') % category.code)

    def name_get(self):
        result = []
        for category in self:
            name = category.name
            if category.code:
                name = f'[{category.code}] {name}'
            if category.icon:
                name = f'{category.icon} {name}'
            result.append((category.id, name))
        return result

    def action_view_document_types(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Document Types in %s') % self.name,
            'res_model': 'due.diligence.document.type',
            'view_mode': 'list,form',
            'domain': [('category_id', '=', self.id)],
            'context': {'default_category_id': self.id},
        }

    def action_view_documents(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Documents in %s') % self.name,
            'res_model': 'due.diligence.document',
            'view_mode': 'list,form',
            'domain': [('document_type_id.category_id', '=', self.id)],
        }