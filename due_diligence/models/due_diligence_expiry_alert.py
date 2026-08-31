from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)


class DueDiligenceExpiryAlert(models.Model):
    _name = 'due.diligence.expiry.alert'
    _description = 'Due Diligence Expiry Alert'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'expiry_date ASC, id DESC'

    # === RELATIONSHIP ===
    document_id = fields.Many2one(
        'due.diligence.document',
        string='Document',
        required=True,
        ondelete='cascade'
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customer',
        related='document_id.partner_id',
        store=True
    )
    document_type_id = fields.Many2one(
        'due.diligence.document.type',
        string='Document Type',
        related='document_id.document_type_id',
        store=True
    )

    # === EXPIRY INFO ===
    expiry_date = fields.Date(
        string='Expiry Date',
        required=True
    )
    days_until_expiry = fields.Integer(
        string='Days Until Expiry',
        compute='_compute_days_until_expiry',
        store=True
    )
    is_expired = fields.Boolean(
        string='Is Expired',
        compute='_compute_is_expired',
        store=True
    )
    is_expiring_soon = fields.Boolean(
        string='Is Expiring Soon',
        compute='_compute_is_expiring_soon',
        store=True
    )
    expiry_status = fields.Selection([
        ('valid', 'Valid'),
        ('expiring_soon', 'Expiring Soon'),
        ('expired', 'Expired'),
    ], string='Expiry Status', compute='_compute_expiry_status', store=True)

    # === ALERT CONFIG ===
    alert_days_before = fields.Integer(
        string='Alert Days Before',
        default=30,
        help='Number of days before expiry to send alert'
    )
    alert_sent = fields.Boolean(
        string='Alert Sent',
        default=False,
        help='Indicates if expiry alert has been sent'
    )
    reminder_sent = fields.Boolean(
        string='Reminder Sent',
        default=False,
        help='Indicates if expiry reminder has been sent'
    )
    last_alert_date = fields.Datetime(
        string='Last Alert Date'
    )

    # === COMPUTED FIELDS ===
    @api.depends('expiry_date')
    def _compute_days_until_expiry(self):
        for alert in self:
            if alert.expiry_date:
                today = fields.Date.today()
                alert.days_until_expiry = (alert.expiry_date - today).days
            else:
                alert.days_until_expiry = 0

    @api.depends('expiry_date')
    def _compute_is_expired(self):
        for alert in self:
            if alert.expiry_date:
                alert.is_expired = alert.expiry_date < fields.Date.today()
            else:
                alert.is_expired = False

    @api.depends('expiry_date')
    def _compute_is_expiring_soon(self):
        for alert in self:
            if alert.expiry_date:
                days = alert.days_until_expiry
                alert.is_expiring_soon = 0 < days <= alert.alert_days_before
            else:
                alert.is_expiring_soon = False

    @api.depends('is_expired', 'is_expiring_soon')
    def _compute_expiry_status(self):
        for alert in self:
            if alert.is_expired:
                alert.expiry_status = 'expired'
            elif alert.is_expiring_soon:
                alert.expiry_status = 'expiring_soon'
            else:
                alert.expiry_status = 'valid'

    def action_send_alert(self):
        """Send expiry alert email"""
        self.ensure_one()
        
        template = self.env.ref('due_diligence.mail_template_expiry_alert', raise_if_not_found=False)
        if template:
            template.send_mail(self.id, force_send=True)
            self.write({
                'alert_sent': True,
                'last_alert_date': fields.Datetime.now(),
            })
            
            # Log activity
            self.document_id.message_post(
                body=_(
                    'Expiry alert sent for document "%s". Expires on %s.'
                ) % (self.document_id.name, self.expiry_date),
                author_id=self.env.user.id
            )

    def action_send_reminder(self):
        """Send expiry reminder email"""
        self.ensure_one()
        
        template = self.env.ref('due_diligence.mail_template_expiry_reminder', raise_if_not_found=False)
        if template:
            template.send_mail(self.id, force_send=True)
            self.reminder_sent = True


class DueDiligenceDocument(models.Model):
    _inherit = 'due.diligence.document'

    # === EXPIRY ALERT FIELDS ===
    expiry_alert_ids = fields.One2many(
        'due.diligence.expiry.alert',
        'document_id',
        string='Expiry Alerts'
    )
    expiry_alert_count = fields.Integer(
        string='Expiry Alert Count',
        compute='_compute_expiry_alert_count'
    )
    has_expiry_alert = fields.Boolean(
        string='Has Expiry Alert',
        compute='_compute_expiry_alert_count'
    )
    latest_expiry_alert_id = fields.Many2one(
        'due.diligence.expiry.alert',
        string='Latest Expiry Alert',
        compute='_compute_latest_expiry_alert'
    )
    expiry_status_display = fields.Char(
        string='Expiry Status',
        compute='_compute_expiry_status_display'
    )

    @api.depends('expiry_alert_ids')
    def _compute_expiry_alert_count(self):
        for doc in self:
            count = len(doc.expiry_alert_ids)
            doc.expiry_alert_count = count
            doc.has_expiry_alert = count > 0

    @api.depends('expiry_alert_ids')
    def _compute_latest_expiry_alert(self):
        for doc in self:
            latest = doc.expiry_alert_ids.sorted('expiry_date', reverse=True)[:1]
            doc.latest_expiry_alert_id = latest.id if latest else False

    @api.depends('expiry_alert_ids', 'expiry_alert_ids.expiry_status')
    def _compute_expiry_status_display(self):
        for doc in self:
            alerts = doc.expiry_alert_ids
            if not alerts:
                doc.expiry_status_display = 'No expiry date'
                continue
            
            statuses = alerts.mapped('expiry_status')
            if 'expired' in statuses:
                doc.expiry_status_display = '⚠️ Expired'
            elif 'expiring_soon' in statuses:
                doc.expiry_status_display = '⏳ Expiring Soon'
            else:
                doc.expiry_status_display = '✅ Valid'

    def action_create_expiry_alert(self):
        """Create expiry alert for this document"""
        self.ensure_one()
        
        if not self.expiry_date:
            raise ValidationError(_('Please set expiry date for this document.'))
        
        # Check if alert already exists
        existing = self.expiry_alert_ids.filtered(
            lambda a: a.expiry_date == self.expiry_date
        )
        if existing:
            raise ValidationError(_('Expiry alert already exists for this expiry date.'))
        
        alert = self.env['due.diligence.expiry.alert'].create({
            'document_id': self.id,
            'expiry_date': self.expiry_date,
            'alert_days_before': 30,
        })
        
        self.message_post(
            body=_(
                'Expiry alert created. Document will expire on %s.'
            ) % self.expiry_date,
            author_id=self.env.user.id
        )
        
        return {
            'type': 'ir.actions.act_window',
            'name': 'Expiry Alert',
            'res_model': 'due.diligence.expiry.alert',
            'res_id': alert.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_view_expiry_alerts(self):
        """View expiry alerts"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Expiry Alerts',
            'res_model': 'due.diligence.expiry.alert',
            'view_mode': 'tree,form',
            'domain': [('document_id', '=', self.id)],
            'context': {
                'default_document_id': self.id,
            },
        }

    @api.model
    def _cron_check_expiry_alerts(self):
        """Cron job: Check and send expiry alerts"""
        today = fields.Date.today()
        target_date = today + timedelta(days=30)

        # ✅ UPDATE STATUS EXPIRED
        expired_docs = self.search([
            ('expiry_date', '!=', False),
            ('expiry_date', '<', today),
            ('state', 'in', ['verified', 'submitted'])
        ])
        expired_docs.write({'state': 'expired'})
        
        # Find documents with expiry date within 30 days
        # Create alerts for expiring documents
        expiring_docs = self.search([
            ('expiry_date', '<=', target_date),
            ('expiry_date', '>=', today),
            ('state', 'in', ['verified', 'submitted'])
        ])
        
        for doc in expiring_docs:
            # Check if alert already exists
            existing = doc.expiry_alert_ids.filtered(
                lambda a: a.expiry_date == doc.expiry_date
            )
            if not existing:
                doc.action_create_expiry_alert()
            else:
                # Send reminder if not sent
                for alert in existing:
                    if not alert.reminder_sent:
                        alert.action_send_reminder()