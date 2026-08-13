from odoo import models, fields

class ProjectTask(models.Model):
    _inherit = 'project.task'

    access_limited_users = fields.Many2many(
        'res.users',
        string='Access Limited Users',
        help='Select users who can access this task',
        domain="[('view_limited_projects_tasks', '=', True)]"
    )