from odoo import models, fields, api
from odoo.exceptions import UserError
from odoo import _

class ProjectTask(models.Model):
    _inherit = 'project.task'

    # ================================================================
    # FIELD UNTUK STAGE MOVEMENT RESTRICTION (INDEPENDEN)
    # ================================================================
    
    stage_restricted = fields.Boolean(
        string='Stage Restricted',
        compute='_compute_stage_restricted',
        store=False,
        help="Indicates if task stage movement is restricted for current user"
    )
    
    restrict_stage_movement = fields.Boolean(
        string='Restrict Stage Movement',
        help='If enabled, only specific users can move this task between stages',
        default=False
    )
    
    # FIELD INI MENGGUNAKAN TABLE SENDIRI, TIDAK BERCAMPUR DENGAN visibility
    allowed_stage_movers = fields.Many2many(
        'res.users',
        string='Allowed Stage Movers',
        help='Users who are allowed to MOVE this task between stages',
        domain="[('share', '=', False)]",
        context={'active_test': False},
        relation='task_stage_movers_rel',  # Table khusus untuk stage movers
        column1='task_id',
        column2='user_id'
    )
    
    stage_restriction_reason = fields.Text(
        string='Stage Restriction Reason',
        compute='_compute_stage_restriction_reason',
        store=False,
        help="Reason why stage movement is restricted"
    )

    # ================================================================
    # COMPUTE METHODS
    # ================================================================

    @api.depends_context('uid')
    def _compute_stage_restricted(self):
        """Compute apakah stage movement dibatasi untuk current user"""
        for task in self:
            user = self.env.user
            
            # Admin selalu bisa move
            if user.has_group('base.group_system'):
                task.stage_restricted = False
                continue
            
            restricted = False
            
            # HANYA cek restriction di level TASK (INDEPENDEN dari visibility)
            if task.restrict_stage_movement:
                if task.allowed_stage_movers:
                    # Hanya user yang terdaftar di allowed_stage_movers yang boleh move
                    if user not in task.allowed_stage_movers:
                        restricted = True
                else:
                    # Task di-restrict tapi tidak ada movers yang ditentukan
                    restricted = True
            
            # Cek restriction di level USER (GLOBAL)
            elif user.restrict_task_stage:
                restricted = True
            
            task.stage_restricted = restricted

    @api.depends_context('uid')
    def _compute_stage_restriction_reason(self):
        """Compute reason for stage restriction"""
        for task in self:
            reasons = []
            user = self.env.user
            
            # HANYA cek restriction di level task
            if task.restrict_stage_movement:
                if task.allowed_stage_movers:
                    if user not in task.allowed_stage_movers:
                        reasons.append(
                            f"Task is restricted. Allowed movers: {', '.join(task.allowed_stage_movers.mapped('name'))}"
                        )
                    else:
                        reasons.append("You are allowed to move this task")
                else:
                    reasons.append("Task stage movement is restricted (no movers specified)")
            
            # Cek restriction di level user
            elif user.restrict_task_stage:
                reasons.append("Your account has stage movement restriction enabled")
            
            if not reasons:
                reasons.append("No stage movement restriction")
            
            task.stage_restriction_reason = '\n'.join(reasons) if reasons else False

    # ================================================================
    # VALIDATION METHODS
    # ================================================================

    def _check_stage_move_allowed(self):
        """Check if current user is allowed to move stage"""
        for task in self:
            user = self.env.user
            
            # Admin selalu bisa
            if user.has_group('base.group_system'):
                return True
            
            # Cek restriction di level task (INDEPENDEN dari visibility)
            if task.restrict_stage_movement:
                if task.allowed_stage_movers:
                    if user not in task.allowed_stage_movers:
                        allowed_names = ', '.join(task.allowed_stage_movers.mapped('name'))
                        raise UserError(
                            _("""You are not allowed to move this task between stages.
                            
                            This task can only be moved by:
                            %s
                            
                            Please contact your project manager.""" % allowed_names)
                        )
                else:
                    raise UserError(
                        _("This task's stage movement is restricted. "
                          "No movers have been specified. "
                          "Please contact your project manager.")
                    )
            
            # Cek restriction di level user (GLOBAL)
            elif user.restrict_task_stage:
                raise UserError(
                    _("You are not allowed to move tasks between stages. "
                      "This restriction is applied to your user account. "
                      "Please contact your system administrator.")
                )
            
            return True

    # ================================================================
    # OVERRIDE METHODS
    # ================================================================

    def write(self, vals):
        """Override write to prevent stage changes when restricted"""
        if 'stage_id' in vals and self:
            for task in self:
                task._check_stage_move_allowed()
        return super().write(vals)

    @api.model
    def _stage_move_validate(self, task_ids, target_stage_id):
        """Validate stage move - called from kanban view"""
        tasks = self.browse(task_ids)
        for task in tasks:
            task._check_stage_move_allowed()
        return True

    @api.model
    def stage_move(self, task_ids, target_stage_id, sequence=None):
        """Override stage_move to add restriction check"""
        tasks = self.browse(task_ids)
        for task in tasks:
            task._check_stage_move_allowed()
        return super().stage_move(task_ids, target_stage_id, sequence=sequence)