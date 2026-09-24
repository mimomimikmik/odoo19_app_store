# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError


class DueDiligenceDocumentAnalytics(models.Model):
    _name = 'due.diligence.document.analytics'
    _description = 'Due Diligence Document Analytics'
    _auto = False  # SQL View
    _table = 'due_diligence_document_analytics'
    _rec_name = 'display_name'

    # === FIELDS ===
    display_name = fields.Char(string='Display Name')
    
    # Source fields
    document_id = fields.Many2one('due.diligence.document', string='Document')
    partner_id = fields.Many2one('res.partner', string='Customer')
    document_type_id = fields.Many2one('due.diligence.document.type', string='Document Type')
    company_id = fields.Many2one('res.company', string='Company')
    
    # Status
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ], string='Status')
    
    # Booleans
    is_verified = fields.Boolean(string='Verified')
    is_required = fields.Boolean(string='Required')
    
    # Dates
    create_date = fields.Date(string='Created Date')
    verified_date = fields.Date(string='Verified Date')
    expiry_date = fields.Date(string='Expiry Date')
    
    # Measures
    document_count = fields.Integer(string='Document Count')
    verified_count = fields.Integer(string='Verified Count')
    submitted_count = fields.Integer(string='Submitted Count')
    rejected_count = fields.Integer(string='Rejected Count')
    expired_count = fields.Integer(string='Expired Count')
    draft_count = fields.Integer(string='Draft Count')
    
    # Timing
    avg_verification_days = fields.Float(string='Avg Verification Days')

    def init(self):
        """Initialize SQL View - Fixed for PostgreSQL compatibility"""
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW due_diligence_document_analytics AS (
                SELECT
                    d.id AS id,
                    d.id AS document_id,
                    d.partner_id,
                    d.document_type_id,
                    d.company_id,
                    d.state,
                    d.verified AS is_verified,
                    d.is_required,
                    d.create_date::date AS create_date,
                    d.verified_date::date AS verified_date,
                    d.expiry_date::date AS expiry_date,
                    CASE
                        WHEN d.verified THEN 1
                        ELSE 0
                    END AS verified_count,
                    CASE
                        WHEN d.state = 'submitted' THEN 1
                        ELSE 0
                    END AS submitted_count,
                    CASE
                        WHEN d.state = 'rejected' THEN 1
                        ELSE 0
                    END AS rejected_count,
                    CASE
                        WHEN d.state = 'expired' THEN 1
                        ELSE 0
                    END AS expired_count,
                    CASE
                        WHEN d.state = 'draft' THEN 1
                        ELSE 0
                    END AS draft_count,
                    EXTRACT(DAY FROM (d.verified_date - d.create_date)) AS avg_verification_days,
                    1 AS document_count,
                    -- ✅ FIX: Gunakan CASE daripada COALESCE untuk handle tipe data berbeda
                    CASE
                        WHEN p.id IS NOT NULL AND dt.id IS NOT NULL THEN 
                            p.name::text || ' - ' || dt.name::text
                        WHEN p.id IS NOT NULL THEN 
                            p.name::text
                        WHEN dt.id IS NOT NULL THEN 
                            dt.name::text
                        ELSE 
                            'Analytics #' || d.id::text
                    END AS display_name
                FROM due_diligence_document d
                LEFT JOIN res_partner p ON d.partner_id = p.id
                LEFT JOIN due_diligence_document_type dt ON d.document_type_id = dt.id
                WHERE d.company_id IS NOT NULL
            )
        """)