from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)


class BulkVerifyWizard(models.TransientModel):
    _name = 'bulk.verify.wizard'
    _description = 'Bulk Verify Documents'

    document_ids = fields.Many2many(
        'due.diligence.document',
        string='Documents',
        required=True,
        help='Select documents to verify'
    )
    verification_notes = fields.Text(
        string='Verification Notes',
        help='Notes for verification'
    )
    set_verified_date = fields.Date(
        string='Verified Date',
        default=fields.Date.today,
        help='Date of verification'
    )
    total_documents = fields.Integer(
        string='Total Documents',
        compute='_compute_stats'
    )
    verified_count = fields.Integer(
        string='Verified Count',
        compute='_compute_stats'
    )

    @api.depends('document_ids')
    def _compute_stats(self):
        for wizard in self:
            wizard.total_documents = len(wizard.document_ids)
            wizard.verified_count = len(wizard.document_ids.filtered(lambda d: d.verified))

    @api.onchange('document_ids')
    def _onchange_document_ids(self):
        """Update document list based on selection"""
        if self.document_ids:
            # Filter only submitted documents
            submitted_docs = self.document_ids.filtered(lambda d: d.state == 'submitted')
            if submitted_docs:
                self.document_ids = submitted_docs

    def _notify_user(self, message, type='success'):
        """Send notification to user using bus"""
        try:
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                'simple_notification',
                {
                    'title': 'Bulk Verify' if type == 'success' else 'Bulk Verify Error',
                    'message': message,
                    'type': type,
                    'sticky': False,
                }
            )
        except Exception as e:
            _logger.warning("Could not send notification: %s", e)

    def action_verify(self):
        """Verify selected documents"""
        self.ensure_one()

        if not self.document_ids:
            raise ValidationError(_('Please select at least one document.'))

        # Check manager access
        if not self.env.user.has_group('due_diligence.group_due_diligence_manager'):
            raise UserError(_('Only Due Diligence Managers can verify documents.'))

        verified_count = 0
        errors = []

        for doc in self.document_ids:
            try:
                if doc.state != 'submitted':
                    errors.append(f"{doc.name}: Document is not submitted (status: {doc.state})")
                    continue

                if doc.verified:
                    errors.append(f"{doc.name}: Document already verified")
                    continue

                # ✅ PERBAIKAN: Handle notes dengan aman
                current_notes = doc.notes or ''
                verification_note = self.verification_notes or ''
                
                if verification_note:
                    updated_notes = current_notes + (f"\nVerification notes: {verification_note}" if current_notes else f"Verification notes: {verification_note}")
                else:
                    updated_notes = current_notes

                # Verify document
                doc.write({
                    'verified': True,
                    'verified_date': self.set_verified_date or fields.Date.today(),
                    'verified_user_id': self.env.user.id,
                    'state': 'verified',
                    'notes': updated_notes,
                })

                # Check if all required documents are verified for the partner
                partner = doc.partner_id
                required_docs = partner.due_diligence_document_ids.filtered(lambda d: d.is_required)
                all_verified = all(doc.verified for doc in required_docs)

                if all_verified and required_docs:
                    partner.due_diligence_status = 'completed'
                    partner.due_diligence_completed = True
                    partner.due_diligence_date = fields.Date.today()
                    partner.due_diligence_user_id = self.env.user.id

                verified_count += 1

            except Exception as e:
                errors.append(f"{doc.name}: {str(e)}")

        # Send notification using _notify_user
        if errors:
            error_msg = _(
                'Verification completed with some errors:\n\n%s\n\n'
                'Successfully verified %s documents.'
            ) % ('\n'.join(errors), verified_count)
            self._notify_user(error_msg, 'warning')
        else:
            self._notify_user(_(
                'Successfully verified %s documents.'
            ) % verified_count, 'success')

        return {'type': 'ir.actions.act_window_close'}


class BulkRejectWizard(models.TransientModel):
    _name = 'bulk.reject.wizard'
    _description = 'Bulk Reject Documents'

    document_ids = fields.Many2many(
        'due.diligence.document',
        string='Documents',
        required=True
    )
    rejection_reason = fields.Text(
        string='Rejection Reason',
        required=True,
        help='Reason for rejecting documents'
    )
    total_documents = fields.Integer(
        string='Total Documents',
        compute='_compute_stats'
    )

    @api.depends('document_ids')
    def _compute_stats(self):
        for wizard in self:
            wizard.total_documents = len(wizard.document_ids)

    def _notify_user(self, message, type='success'):
        """Send notification to user using bus"""
        try:
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                'simple_notification',
                {
                    'title': 'Bulk Reject' if type == 'success' else 'Bulk Reject Error',
                    'message': message,
                    'type': type,
                    'sticky': False,
                }
            )
        except Exception as e:
            _logger.warning("Could not send notification: %s", e)

    def action_reject(self):
        """Reject selected documents"""
        self.ensure_one()

        if not self.document_ids:
            raise ValidationError(_('Please select at least one document.'))

        if not self.rejection_reason:
            raise ValidationError(_('Please provide a rejection reason.'))

        # Check manager access
        if not self.env.user.has_group('due_diligence.group_due_diligence_manager'):
            raise UserError(_('Only Due Diligence Managers can reject documents.'))

        rejected_count = 0
        errors = []

        for doc in self.document_ids:
            try:
                if doc.state == 'verified':
                    errors.append(f"{doc.name}: Document already verified, cannot reject")
                    continue

                # ✅ PERBAIKAN: Set rejection reason dengan aman
                doc.write({
                    'verified': False,
                    'state': 'rejected',
                    'rejection_reason': self.rejection_reason,
                })

                partner = doc.partner_id
                partner.due_diligence_status = 'rejected'
                partner.due_diligence_completed = False

                rejected_count += 1

            except Exception as e:
                errors.append(f"{doc.name}: {str(e)}")

        if errors:
            error_msg = _(
                'Rejection completed with some errors:\n\n%s\n\n'
                'Successfully rejected %s documents.'
            ) % ('\n'.join(errors), rejected_count)
            self._notify_user(error_msg, 'warning')
        else:
            self._notify_user(_(
                'Successfully rejected %s documents.'
            ) % rejected_count, 'success')

        return {'type': 'ir.actions.act_window_close'}