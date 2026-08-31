{
    'name': 'Due Diligence Management',
    'version': '19.0.1.0',
    'category': 'Sales',
    'summary': 'Manage customer document verification and compliance workflow',
    'description': """
        Due Diligence Management
        =========================
        Manage customer document verification, monitor due diligence status, 
        and control invoice creation through a structured compliance workflow.
        
        Key Features:
        - Document Type Management
        - Document Verification
        - Due Diligence Tracking
        - Invoice Approval Control
        - Dashboard Monitoring 📊
        - Version Control
        - Portal Integration 🌐
        - Analytics & Reporting 📈
    """,
    'author': 'Helmi Ananda Putra',
    'website': '~',
    'depends': ['account', 'mail', 'web', 'portal', 'website', 'base'],
    'data': [
        'security/due_diligence_security.xml',
        'security/ir.model.access.csv',
        'data/due_diligence_data.xml',
        'data/due_diligence_expiry_alert_data.xml',
        'views/due_diligence_dashboard_views.xml',
        'views/res_company_views.xml',
        'views/res_partner_views.xml',
        'views/due_diligence_category_views.xml',
        'views/due_diligence_document_type_views.xml',
        'views/due_diligence_document_views.xml',
        'views/account_move_views.xml',
        'views/document_version_restore_wizard_views.xml',        
        'views/bulk_upload_wizard_views.xml',
        'views/due_diligence_expiry_alert_views.xml',
        'views/portal_templates.xml',
        'views/due_diligence_public_upload_views.xml',
        'views/due_diligence_analytics_views.xml',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'assets': {
        'web.assets_backend': [
            'due_diligence/static/src/js/due_diligence_dashboard.js',
            'due_diligence/static/src/js/due_diligence_analytics.js',
            'due_diligence/static/src/js/drag_drop_upload.js',
            'due_diligence/static/src/scss/due_diligence_dashboard.scss',
            'due_diligence/static/src/scss/drag_drop_upload.scss',
            'due_diligence/static/src/xml/due_diligence_dashboard.xml',
        ],
    },
}