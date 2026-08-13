from odoo import models, fields

class ProjectProject(models.Model):
    _inherit = 'project.project'

    access_limited_users = fields.Many2many(
        'res.users',
        string='Access Limited Users',
        help='Select users who can access this project',
        domain="[('view_limited_projects_tasks', '=', True)]"
    )