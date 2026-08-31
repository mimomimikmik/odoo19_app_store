# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
from odoo.exceptions import AccessError, MissingError
from datetime import datetime
import base64
import logging

_logger = logging.getLogger(__name__)

class DueDiligenceMain(http.Controller):
    
    @http.route('/due-diligence/test', type='http', auth='public', website=True)
    def test(self):
        return "<h1>✅ Route Working!</h1><p>Controller dari main.py</p>"
    
    # ============================================================
    # PUBLIC UPLOAD (Tanpa Login)
    # ============================================================
    
    @http.route('/due-diligence/upload/<string:token>', type='http', auth='public', website=True)
    def public_upload_page(self, token, **kw):
        """Public upload page for customers (no login required)"""
        try:
            _logger.info(f"Public upload page accessed with token: {token}")
            
            # Cari upload record berdasarkan token
            upload = request.env['due.diligence.public.upload'].sudo().search([
                ('token', '=', token),
                ('state', 'in', ['sent', 'in_progress'])
            ], limit=1)
            
            if not upload:
                _logger.warning(f"Upload not found for token: {token}")
                return request.render("due_diligence.public_upload_invalid")
            
            _logger.info(f"Upload found: {upload.id} - {upload.name}")
            
            # Cek expired
            if upload.expiry_date and upload.expiry_date < datetime.now():
                _logger.warning(f"Upload expired: {upload.id}")
                return request.render("due_diligence.public_upload_expired")
            
            # Update access info
            upload.sudo().write({
                'last_accessed': datetime.now(),
                'access_count': upload.access_count + 1,
                'state': 'in_progress' if upload.state == 'sent' else upload.state
            })
            
            # Get document types
            doc_types = request.env['due.diligence.document.type'].sudo().search([
                ('active', '=', True)
            ], order='sequence')
            
            values = {
                'upload': upload,
                'doc_types': doc_types,
                'partner': upload.partner_id,
                'message': upload.message,
            }
            
            return request.render("due_diligence.public_upload_page", values)
            
        except Exception as e:
            _logger.error(f"Error in public_upload_page: {str(e)}", exc_info=True)
            return f"<h1>Error</h1><p>{str(e)}</p><pre>{e.__class__.__name__}</pre>"
    
    @http.route('/due-diligence/upload/<string:token>/submit', type='http', auth='public', website=True, methods=['POST'])
    def public_upload_submit(self, token, **post):
        """Submit uploaded documents from public page"""
        try:
            _logger.info(f"Public upload submit for token: {token}")
            
            upload = request.env['due.diligence.public.upload'].sudo().search([
                ('token', '=', token),
                ('state', 'in', ['sent', 'in_progress'])
            ], limit=1)
            
            if not upload:
                return request.redirect('/')
            
            if upload.expiry_date and upload.expiry_date < datetime.now():
                return request.render("due_diligence.public_upload_expired")
            
            # Process uploaded files
            uploaded_count = 0
            errors = []
            
            for key, value in post.items():
                if key.startswith('document_file_'):
                    doc_id = int(key.split('_')[-1])
                    doc_line = upload.document_ids.filtered(lambda d: d.id == doc_id)
                    if doc_line and value:
                        try:
                            # Get file data
                            file_data = value.read()
                            filename = value.filename
                            
                            # Update document line
                            doc_line.sudo().write({
                                'document_file': base64.b64encode(file_data),
                                'filename': filename,
                                'uploaded_by': upload.partner_id.id,
                                'uploaded_date': datetime.now(),
                            })
                            
                            # Update document number if provided
                            doc_number_key = f'document_number_{doc_id}'
                            if post.get(doc_number_key):
                                doc_line.sudo().write({
                                    'document_number': post.get(doc_number_key)
                                })

                            # Update issue date if provided
                            issue_key = f'issue_date_{doc_id}'
                            if post.get(issue_key):
                                doc_line.sudo().write({
                                    'issue_date': post.get(issue_key)
                                })
                            
                            # Update expiry date if provided
                            expiry_key = f'expiry_date_{doc_id}'
                            if post.get(expiry_key):
                                doc_line.sudo().write({
                                    'expiry_date': post.get(expiry_key)
                                })
                            
                            uploaded_count += 1
                            
                        except Exception as e:
                            _logger.error(f"Error uploading file: {str(e)}")
                            errors.append(f"{doc_line.document_type_name}: {str(e)}")
            
            # Create due diligence documents from uploaded files
            created_count = 0
            if uploaded_count > 0:
                for doc_line in upload.document_ids.filtered(lambda d: d.document_file):
                    try:
                        # Create actual due diligence document
                        doc_vals = {
                            'partner_id': upload.partner_id.id,
                            'document_type_id': doc_line.document_type_id.id,
                            'name': doc_line.name or f"{doc_line.document_type_id.name} - {upload.partner_id.name}",
                            'document_file': doc_line.document_file,
                            'filename': doc_line.filename,
                            'document_number': doc_line.document_number,
                            'expiry_date': doc_line.expiry_date,
                            'issue_date': doc_line.issue_date,
                            'issued_by': doc_line.issued_by,
                            'notes': doc_line.notes or f"Uploaded via public link by {upload.partner_id.name}",
                            'is_required': doc_line.is_required,
                            'state': 'submitted',
                            'company_id': upload.company_id.id or request.env.company.id,
                        }
                        
                        doc = request.env['due.diligence.document'].sudo().create(doc_vals)
                        created_count += 1
                        
                        # Update partner status
                        partner = upload.partner_id
                        if hasattr(partner, 'due_diligence_status') and partner.due_diligence_status == 'not_started':
                            partner.sudo().write({
                                'due_diligence_status': 'in_progress'
                            })
                    
                    except ValidationError as e:
                        _logger.error(f"Validation error: {str(e)}")
                        errors.append(f"Validation error for {doc_line.document_type_name}: {str(e)}")
                    except Exception as e:
                        _logger.error(f"Error creating document: {str(e)}")
                        errors.append(f"Create document error: {str(e)}")
                
                # Update upload status
                upload.sudo().write({
                    'state': 'completed'
                })
                
                # Notify internal user
                try:
                    manager_group = request.env.ref('due_diligence.group_due_diligence_manager', raise_if_not_found=False)
                    if manager_group:
                        manager_users = manager_group.user_ids
                        for user in manager_users:
                            user.partner_id.message_post(
                                body=f"""
                                <strong>New documents uploaded via public link</strong>
                                <br/>
                                Customer: {upload.partner_id.name}
                                <br/>
                                Documents uploaded: {created_count}
                                <br/>
                                <a href="/odoo/action-due_diligence.action_due_diligence_document">View Documents</a>
                                """,
                                message_type='notification',
                            )
                except Exception as e:
                    _logger.warning(f"Error sending notification: {str(e)}")
            
            # Redirect to success page
            return request.render("due_diligence.public_upload_success", {
                'upload': upload,
                'uploaded_count': uploaded_count,
                'errors': errors,
                'created_count': created_count,
            })
            
        except Exception as e:
            _logger.error(f"Error in public_upload_submit: {str(e)}", exc_info=True)
            return f"<h1>Error in Submit</h1><p>{str(e)}</p><pre>{e.__class__.__name__}</pre>"


    @http.route('/due-diligence/debug/token/<string:token>', type='http', auth='public', website=True)
    def debug_token(self, token, **kw):
        """Debug token"""
        try:
            upload = request.env['due.diligence.public.upload'].sudo().search([
                ('token', '=', token)
            ], limit=1)
            
            if upload:
                return f"""
                <h1>✅ Token Found!</h1>
                <table border="1" cellpadding="5">
                    <tr><td>ID</td><td>{upload.id}</td></tr>
                    <tr><td>Name</td><td>{upload.name}</td></tr>
                    <tr><td>Customer</td><td>{upload.partner_id.name}</td></tr>
                    <tr><td>State</td><td>{upload.state}</td></tr>
                    <tr><td>Expiry</td><td>{upload.expiry_date}</td></tr>
                    <tr><td>Document Count</td><td>{upload.document_count}</td></tr>
                    <tr><td>Uploaded Count</td><td>{upload.uploaded_count}</td></tr>
                </table>
                <h3>Documents:</h3>
                <ul>
                """
                for doc in upload.document_ids:
                    html += f"<li>{doc.document_type_name} - {'Uploaded' if doc.document_file else 'Not uploaded'}</li>"
                html += "</ul>"
                return html
            else:
                return f"<h1>❌ Token Not Found</h1><p>Token: {token}</p><p>Check that the token exists and state is 'sent' or 'in_progress'</p>"
        except Exception as e:
            return f"<h1>❌ Error</h1><p>{str(e)}</p>"