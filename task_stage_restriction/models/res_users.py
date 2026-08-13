from odoo import models, fields

class ResUsers(models.Model):
    _inherit = 'res.users'

    restrict_task_stage = fields.Boolean(
        string='Restrict Task Stage',
        help='Enable this to restrict user from moving tasks between stages',
        default=False
    )