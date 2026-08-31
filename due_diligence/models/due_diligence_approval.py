# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError
import logging
import json

_logger = logging.getLogger(__name__)


class DueDiligenceApprovalRule(models.Model):
    _name = 'due.diligence.approval.rule'
    _description = 'Due Diligence Approval Rule'
    _order = 'sequence, name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Rule Name',
        required=True,
        translate=True
    )
    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Order of execution'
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

    # === APPLIES TO ===
    model_id = fields.Many2one(
        'ir.model',
        string='Model',
        domain="[('model', 'in', ['due.diligence.document'])]",
        default=lambda self: self._get_default_model(),
        ondelete='set null'
    )
    document_type_ids = fields.Many2many(
        'due.diligence.document.type',
        string='Document Types',
        help='Apply rule only to these document types. Leave empty for all.'
    )
    partner_category_ids = fields.Many2many(
        'res.partner.category',
        string='Customer Tags',
        help='Apply rule only to customers with these tags'
    )
    country_ids = fields.Many2many(
        'res.country',
        string='Countries',
        help='Apply rule only to customers from these countries'
    )

    # === CONDITIONS ===
    condition_type = fields.Selection([
        ('always', 'Always Apply'),
        ('field_condition', 'Field Condition'),
        ('python', 'Python Code'),
    ], string='Condition Type', default='always', required=True)

    field_condition = fields.Text(
        string='Field Condition',
        help='Example: partner_id.due_diligence_status == "in_progress"\n'
             'Available fields: partner_id, document_type_id, expiry_date, is_required, state'
    )
    python_condition = fields.Text(
        string='Python Condition',
        help='Python code that returns True/False.\n'
             'Available variables: record (current document), user (current user)'
    )

    # === APPROVAL LEVELS ===
    approval_level_ids = fields.One2many(
        'due.diligence.approval.level',
        'rule_id',
        string='Approval Levels'
    )
    level_count = fields.Integer(
        string='Level Count',
        compute='_compute_level_count'
    )

    # === NOTIFICATION ===
    notify_approvers = fields.Boolean(
        string='Notify Approvers',
        default=True,
        help='Send email notification to approvers when document is submitted'
    )
    notify_requester_on_approve = fields.Boolean(
        string='Notify Requester on Approve',
        default=True,
        help='Send email notification to requester when document is approved'
    )
    notify_requester_on_reject = fields.Boolean(
        string='Notify Requester on Reject',
        default=True,
        help='Send email notification to requester when document is rejected'
    )

    @api.depends('approval_level_ids')
    def _compute_level_count(self):
        for rule in self:
            rule.level_count = len(rule.approval_level_ids)

    def _get_default_model(self):
        model = self.env['ir.model'].search([('model', '=', 'due.diligence.document')], limit=1)
        return model.id if model else False

    @api.constrains('approval_level_ids')
    def _check_approval_levels(self):
        for rule in self:
            if rule.approval_level_ids:
                sequences = rule.approval_level_ids.mapped('sequence')
                if len(sequences) != len(set(sequences)):
                    raise ValidationError(_('Approval levels must have unique sequence numbers.'))

    def unlink(self):
        """Prevent deletion of rules that are in use"""
        for rule in self:
            requests = self.env['due.diligence.approval.request'].search([
                ('rule_id', '=', rule.id),
                ('state', 'in', ['pending', 'in_progress'])
            ])
            if requests:
                raise ValidationError(_(
                    'Cannot delete rule "%s" because it has pending approval requests.\n'
                    'Please cancel or complete the approval requests first.'
                ) % rule.name)
        return super(DueDiligenceApprovalRule, self).unlink()

    def _evaluate_condition(self, record):
        """Evaluate if rule applies to the given record"""
        self.ensure_one()

        # Check document type
        if self.document_type_ids and record.document_type_id not in self.document_type_ids:
            return False

        # Check partner category
        if self.partner_category_ids and record.partner_id.category_id:
            if not any(cat in self.partner_category_ids for cat in record.partner_id.category_id):
                return False

        # Check country
        if self.country_ids and record.partner_id.country_id not in self.country_ids:
            return False

        # Evaluate condition
        if self.condition_type == 'always':
            return True

        elif self.condition_type == 'field_condition':
            try:
                local_vars = {'record': record, 'user': self.env.user}
                return eval(self.field_condition, {}, local_vars)
            except Exception as e:
                _logger.warning(f"Error evaluating field condition: {e}")
                return False

        elif self.condition_type == 'python':
            try:
                local_vars = {'record': record, 'user': self.env.user}
                return eval(self.python_condition, {}, local_vars)
            except Exception as e:
                _logger.warning(f"Error evaluating python condition: {e}")
                return False

        return False

    def _get_applicable_rule(self, record):
        """Get the first active rule that applies to the record"""
        rules = self.search([
            ('active', '=', True),
            ('company_id', 'in', [record.company_id.id, False])
        ], order='sequence')
        
        for rule in rules:
            if rule._evaluate_condition(record):
                return rule
        return False


class DueDiligenceApprovalLevel(models.Model):
    _name = 'due.diligence.approval.level'
    _description = 'Approval Level'
    _order = 'sequence'

    rule_id = fields.Many2one(
        'due.diligence.approval.rule',
        string='Rule',
        required=True,
        ondelete='cascade'
    )
    sequence = fields.Integer(
        string='Sequence',
        default=10,
        required=True,
        help='Order of approval level'
    )
    name = fields.Char(
        string='Level Name',
        required=True,
        default=lambda self: self._get_default_name()
    )
    approver_type = fields.Selection([
        ('user', 'Specific User'),
        ('group', 'User Group'),
        ('manager', 'Manager (Hierarchy)'),
        ('dynamic', 'Dynamic (Python)'),
    ], string='Approver Type', required=True, default='user')

    approver_user_id = fields.Many2one(
        'res.users',
        string='Approver User',
        help='Specific user who must approve'
    )
    approver_group_id = fields.Many2one(
        'res.groups',
        string='Approver Group',
        help='Any user in this group can approve'
    )
    approver_field = fields.Char(
        string='Approver Field',
        help='Field name from the document that contains the approver (Many2one to res.users)'
    )
    python_approver = fields.Text(
        string='Python Approver',
        help='Python code that returns the approver user ID (int) or recordset'
    )
    can_self_approve = fields.Boolean(
        string='Can Self Approve',
        default=False,
        help='Allow requester to approve their own document'
    )
    is_final_level = fields.Boolean(
        string='Is Final Level',
        default=False,
        help='This is the last approval level. Document will be approved after this level.'
    )

    def _get_default_name(self):
        return f"Level {self.sequence or 10}"

    def _get_approver(self, record):
        """Get the approver for this level based on the document"""
        self.ensure_one()
        
        if self.approver_type == 'user':
            return self.approver_user_id
        
        elif self.approver_type == 'group':
            return self.approver_group_id.users[:1] if self.approver_group_id else False
        
        elif self.approver_type == 'manager':
            if record.create_uid:
                return record.create_uid.parent_id
            return False
        
        elif self.approver_type == 'dynamic':
            try:
                local_vars = {'record': record, 'user': self.env.user}
                result = eval(self.python_approver, {}, local_vars)
                if isinstance(result, int):
                    return self.env['res.users'].browse(result)
                elif isinstance(result, models.Model):
                    return result
                return False
            except Exception as e:
                _logger.warning(f"Error evaluating dynamic approver: {e}")
                return False
        
        return False

    def _get_approver_email(self, record):
        """Get approver email for notification"""
        approver = self._get_approver(record)
        if approver and approver.email:
            return approver.email
        return False

    def _get_approver_name(self, record):
        """Get approver name for display"""
        approver = self._get_approver(record)
        if approver:
            return approver.name
        return 'Unknown Approver'


class DueDiligenceApprovalRequest(models.Model):
    _name = 'due.diligence.approval.request'
    _description = 'Approval Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date DESC'

    name = fields.Char(
        string='Reference',
        required=True,
        default=lambda self: self._get_default_name()
    )
    document_id = fields.Many2one(
        'due.diligence.document',
        string='Document',
        required=True,
        ondelete='cascade'
    )
    rule_id = fields.Many2one(
        'due.diligence.approval.rule',
        string='Rule',
        required=True
    )
    requested_by = fields.Many2one(
        'res.users',
        string='Requested By',
        default=lambda self: self.env.user
    )
    request_date = fields.Datetime(
        string='Request Date',
        default=fields.Datetime.now
    )

    # === STATE ===
    state = fields.Selection([
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='pending', tracking=True)

    # === LEVELS ===
    current_level = fields.Integer(
        string='Current Level',
        default=0,
        help='Index of current approval level (0-based)'
    )
    approval_line_ids = fields.One2many(
        'due.diligence.approval.line',
        'request_id',
        string='Approval Lines'
    )
    approval_line_count = fields.Integer(
        string='Approval Lines',
        compute='_compute_line_counts'
    )
    completed_line_count = fields.Integer(
        string='Completed Lines',
        compute='_compute_line_counts'
    )

    # === CURRENT APPROVER (untuk display) ===
    current_approver_id = fields.Many2one(
        'res.users',
        string='Current Approver',
        compute='_compute_current_approver',
        store=False
    )
    current_approver_name = fields.Char(
        string='Current Approver Name',
        compute='_compute_current_approver',
        store=False
    )

    @api.depends('state', 'current_level', 'approval_line_ids', 'approval_line_ids.status')
    def _compute_current_approver(self):
        for request in self:
            if request.state in ['pending', 'in_progress']:
                pending_lines = request.approval_line_ids.filtered(
                    lambda l: l.level_sequence == request.current_level and l.status == 'pending'
                )
                if pending_lines:
                    first_line = pending_lines[0]
                    request.current_approver_id = first_line.approver_id.id
                    request.current_approver_name = first_line.approver_name or 'Unknown Approver'
                else:
                    any_pending = request.approval_line_ids.filtered(
                        lambda l: l.status == 'pending'
                    ).sorted('level_sequence')
                    if any_pending:
                        first_line = any_pending[0]
                        request.current_approver_id = first_line.approver_id.id
                        request.current_approver_name = first_line.approver_name or 'Unknown Approver'
                    else:
                        request.current_approver_id = False
                        request.current_approver_name = 'No pending approver'
            else:
                request.current_approver_id = False
                request.current_approver_name = 'No pending approver'

    @api.depends('approval_line_ids', 'approval_line_ids.status')
    def _compute_line_counts(self):
        for request in self:
            lines = request.approval_line_ids
            request.approval_line_count = len(lines)
            request.completed_line_count = len(lines.filtered(lambda l: l.status in ['approved', 'rejected']))

    def _get_default_name(self):
        return self.env['ir.sequence'].next_by_code('due.diligence.approval.request') or 'New'

    def action_submit(self):
        """Submit for approval - move from pending to in_progress"""
        self.ensure_one()
        
        if self.state != 'pending':
            raise ValidationError(_('Request is already submitted.'))

        if not self.approval_line_ids:
            # No approval lines - automatically approve
            self.state = 'approved'
            self.document_id.state = 'verified'
            self.document_id.verified = True
            self.document_id.verified_date = fields.Date.today()
            self.document_id.verified_user_id = self.env.user.id
            return True

        # Start first level
        self.state = 'in_progress'
        self.current_level = 0
        self._process_current_level()

    def _process_current_level(self):
        """Process the current approval level"""
        self.ensure_one()
        
        lines = self.approval_line_ids.filtered(lambda l: l.level_sequence == self.current_level)
        
        for line in lines:
            if line.status != 'pending':
                continue

            # ✅ CEK APAKAH LINE MASIH ADA
            if not line.exists():
                _logger.warning(f"Line {line.id} no longer exists, skipping")
                continue

            if not line.level_id.can_self_approve:
                if line.approver_id == self.requested_by:
                    line.status = 'blocked'
                    line.reason = _('Self-approval is not allowed for this level.')
                    continue

            # ✅ CEK APPROVER DAN EMAIL SEBELUM KIRIM
            if line.approver_id and line.approver_email:
                self._send_approval_notification(line)
            else:
                _logger.warning(f"No approver or email for line {line.id}, skipping notification")
            
            if line.approver_id:
                self.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary=f'Approval required: {self.document_id.name}',
                    user_id=line.approver_id.id,
                    note=f'Level: {line.level_id.name}\nDocument: {self.document_id.name}\nCustomer: {self.document_id.partner_id.name}'
                )

    def _send_approval_notification(self, line):
        """Send email notification to approver"""
        self.ensure_one()
        
        # ✅ CEK APAKAH LINE MASIH ADA
        if not line or not line.exists():
            _logger.warning(f"Approval line {line.id if line else 'None'} no longer exists, skipping notification")
            return False
        
        # ✅ CEK APPROVER EMAIL
        if not line.approver_email:
            _logger.warning(f"No email for approver on line {line.id}, skipping notification")
            return False
        
        # ✅ CEK TEMPLATE
        template = self.env.ref('due_diligence.mail_template_approval_notification', raise_if_not_found=False)
        if not template:
            _logger.warning("Approval notification template not found")
            return False
        
        try:
            # ✅ KIRIM EMAIL DENGAN HANDLING ERROR
            email_values = {
                'email_to': line.approver_email,
                'email_from': self.env.user.email_formatted or '',
            }
            template.send_mail(line.id, force_send=True, email_values=email_values)
            _logger.info(f"✅ Approval notification sent to {line.approver_email}")
            return True
        except Exception as e:
            _logger.error(f"❌ Failed to send approval notification: {e}")
            return False

    def action_approve(self, line_id=None):
        """Approve current level"""
        self.ensure_one()

        if self.state not in ['pending', 'in_progress']:
            raise ValidationError(_('Request is already completed.'))

        lines = self.approval_line_ids.filtered(
            lambda l: l.level_sequence == self.current_level and l.status == 'pending'
        )

        if line_id:
            lines = lines.filtered(lambda l: l.id == line_id)

        if not lines:
            raise ValidationError(_('No pending approval found at current level.'))

        current_user = self.env.user
        for line in lines:
            if line.approver_id != current_user:
                raise UserError(_('You are not authorized to approve this document.'))

            line.write({
                'status': 'approved',
                'approved_date': fields.Datetime.now(),
                'approved_by': current_user.id,
                'reason': _('Approved by %s') % current_user.name,
            })

        all_approved = all(
            l.status == 'approved' for l in self.approval_line_ids
            if l.level_sequence == self.current_level
        )

        if not all_approved:
            return True

        next_level = self.current_level + 1
        max_level = max(self.approval_line_ids.mapped('level_sequence') or [0])

        if next_level <= max_level:
            self.current_level = next_level
            self._process_current_level()
        else:
            self.state = 'approved'
            self.document_id.write({
                'state': 'verified',
                'verified': True,
                'verified_date': fields.Date.today(),
                'verified_user_id': current_user.id,
            })
            self.message_post(
                body=_('Document approved by %s') % current_user.name,
                author_id=current_user.id
            )

        return True

    def action_reject(self, line_id=None, reason=None):
        """Reject current level"""
        self.ensure_one()

        if self.state not in ['pending', 'in_progress']:
            raise ValidationError(_('Request is already completed.'))

        lines = self.approval_line_ids.filtered(
            lambda l: l.level_sequence == self.current_level and l.status == 'pending'
        )

        if line_id:
            lines = lines.filtered(lambda l: l.id == line_id)

        if not lines:
            raise ValidationError(_('No pending approval found at current level.'))

        current_user = self.env.user
        for line in lines:
            if line.approver_id != current_user:
                raise UserError(_('You are not authorized to reject this document.'))

            reject_reason = reason or self.env.context.get('rejection_reason') or _('Rejected by %s') % current_user.name

            line.write({
                'status': 'rejected',
                'approved_date': fields.Datetime.now(),
                'approved_by': current_user.id,
                'reason': reject_reason,
            })

        self.state = 'rejected'
        self.document_id.write({
            'state': 'rejected',
            'verified': False,
            'rejection_reason': reason or _('Rejected at approval level %s') % (self.current_level + 1),
        })

        self.message_post(
            body=_('Document rejected by %s. Reason: %s') % (current_user.name, reason or 'No reason provided'),
            author_id=current_user.id
        )

        return True

    def action_cancel(self):
        """Cancel the approval request"""
        self.ensure_one()
        
        if self.state in ['approved', 'rejected', 'cancelled']:
            raise ValidationError(_('Request is already completed.'))

        self.state = 'cancelled'
        self.document_id.state = 'draft'

        self.message_post(
            body=_('Approval request cancelled by %s') % self.env.user.name,
            author_id=self.env.user.id
        )


class DueDiligenceApprovalLine(models.Model):
    _name = 'due.diligence.approval.line'
    _description = 'Approval Line'
    _order = 'level_sequence'

    request_id = fields.Many2one(
        'due.diligence.approval.request',
        string='Request',
        required=True,
        ondelete='cascade'
    )
    level_id = fields.Many2one(
        'due.diligence.approval.level',
        string='Level',
        required=True
    )
    level_sequence = fields.Integer(
        string='Level Sequence',
        related='level_id.sequence',
        store=True
    )
    level_name = fields.Char(
        string='Level Name',
        related='level_id.name',
        store=True
    )

    # === APPROVER ===
    approver_id = fields.Many2one(
        'res.users',
        string='Approver',
        compute='_compute_approver',
        store=True
    )
    approver_name = fields.Char(
        string='Approver Name',
        compute='_compute_approver',
        store=True
    )
    approver_email = fields.Char(
        string='Approver Email',
        compute='_compute_approver',
        store=True
    )

    # === STATUS ===
    status = fields.Selection([
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('blocked', 'Blocked'),
        ('skipped', 'Skipped'),
    ], string='Status', default='pending', tracking=True)

    approved_by = fields.Many2one(
        'res.users',
        string='Approved By'
    )
    approved_date = fields.Datetime(
        string='Approval Date'
    )
    reason = fields.Text(
        string='Reason'
    )

    @api.depends('level_id', 'request_id.document_id')
    def _compute_approver(self):
        for line in self:
            if line.level_id and line.request_id.document_id:
                approver = line.level_id._get_approver(line.request_id.document_id)
                if approver:
                    line.approver_id = approver.id
                    line.approver_name = approver.name
                    line.approver_email = approver.email
                else:
                    line.approver_id = False
                    line.approver_name = 'No Approver Set'
                    line.approver_email = False
            else:
                line.approver_id = False
                line.approver_name = 'No Approver Set'
                line.approver_email = False