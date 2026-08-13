from odoo import models, fields

class ResUsers(models.Model):
    _inherit = 'res.users'

    view_limited_projects_tasks = fields.Boolean(
        string='View Limited Projects and Tasks',
        help='Enable this to allow the user to view restricted projects and tasks',
        default=False
    )