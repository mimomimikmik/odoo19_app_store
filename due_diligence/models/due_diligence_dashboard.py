from odoo import fields, models, api


class DueDiligenceDashboard(models.TransientModel):
    _name = 'due.diligence.dashboard'
    _description = 'Due Diligence Dashboard'
    _log_access = True
    
    display_name = fields.Char(
        string='Display Name',
        compute='_compute_display_name'
    )
    
    def _compute_display_name(self):
        for record in self:
            record.display_name = "Due Diligence Dashboard"