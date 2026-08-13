from odoo import models, fields, api
from odoo.exceptions import UserError
from odoo import _

class TaskStageRestriction(models.Model):
    _name = 'task.stage.restriction'
    _description = 'Task Stage Restriction'

    user_id = fields.Many2one('res.users', string='User', required=True)
    restrict_stage = fields.Boolean(string='Restrict Stage Movement', default=False)

    @api.model
    def restrict_stage_move(self, task_id, stage_id):
        """Check if task stage move is allowed"""
        task = self.env['project.task'].browse(task_id)
        if not task.exists():
            return False

        user = self.env.user
        if user.restrict_task_stage and not user.has_group('base.group_system'):
            raise UserError(
                _("You are not allowed to move tasks between stages. "
                  "Please contact your system administrator.")
            )
        return True