from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
from odoo.exceptions import AccessError, MissingError
from odoo.tools import consteq
from datetime import datetime
from datetime import date
import base64


class PortalDueDiligence(CustomerPortal):

    def _prepare_portal_layout_values(self):
        values = super()._prepare_portal_layout_values()
        
        partner = request.env.user.partner_id
        if partner:
            documents = request.env['due.diligence.document'].search([
                ('partner_id', '=', partner.id)
            ])
            values.update({
                'due_diligence_document_count': len(documents),
                'verified_document_count': len(documents.filtered(lambda d: d.verified)),
                'pending_document_count': len(documents.filtered(lambda d: d.state == 'submitted')),
                'rejected_document_count': len(documents.filtered(lambda d: d.state == 'rejected')),
            })
        return values

    @http.route(['/my/due_diligence', '/my/due_diligence/page/<int:page>'], type='http', auth="user", website=True)
    def portal_my_due_diligence(self, page=1, sortby=None, search=None, **kw):
        """Display customer's due diligence documents"""
        values = self._prepare_portal_layout_values()
        partner = request.env.user.partner_id
        
        # Default sort
        if not sortby:
            sortby = 'create_date desc'
        
        # Search domain
        domain = [('partner_id', '=', partner.id)]
        if search:
            domain += [
                '|', '|',
                ('name', 'ilike', search),
                ('document_type_id.name', 'ilike', search),
                ('document_number', 'ilike', search)
            ]
        
        # Get documents
        documents = request.env['due.diligence.document'].search(domain, order=sortby)
        
        # Pager
        pager = portal_pager(
            url="/my/due_diligence",
            url_args={'sortby': sortby, 'search': search},
            total=len(documents),
            page=page,
            step=self._items_per_page
        )
        
        # Slice documents for current page
        documents = documents[pager['offset']:pager['offset'] + self._items_per_page]
        
        # Counts by status
        partner_docs = request.env['due.diligence.document'].search([('partner_id', '=', partner.id)])

        # Get document types for dropdown (gunakan sudo agar bisa diakses)
        document_types = request.env['due.diligence.document.type'].sudo().search([])

        today = date.today()
        
        values.update({
            'documents': documents,
            'page_name': 'due_diligence',
            'pager': pager,
            'default_url': '/my/due_diligence',
            'sortby': sortby,
            'search': search,
            'total_documents': len(partner_docs),
            'verified_count': len(partner_docs.filtered(lambda d: d.verified)),
            'pending_count': len(partner_docs.filtered(lambda d: d.state == 'submitted')),
            'rejected_count': len(partner_docs.filtered(lambda d: d.state == 'rejected')),
            'draft_count': len(partner_docs.filtered(lambda d: d.state == 'draft')),
            'document_types': document_types,
            'today': today,
        })
        
        return request.render("due_diligence.portal_my_due_diligence", values)

    @http.route(['/my/due_diligence/<int:document_id>'], type='http', auth="user", website=True)
    def portal_due_diligence_document(self, document_id, **kw):
        """Display single document details"""
        try:
            document = request.env['due.diligence.document'].browse(document_id).exists()
            if not document:
                raise MissingError("Document not found")
            
            # Security: Ensure customer only sees their own documents
            if document.partner_id.id != request.env.user.partner_id.id:
                raise AccessError("You don't have access to this document")
            
        except (AccessError, MissingError):
            return request.redirect('/my')
        
        # Get versions
        versions = document.version_ids.sorted('create_date', reverse=True)

        today = date.today()
        
        values = {
            'document': document,
            'versions': versions,
            'page_name': 'due_diligence_document',
            'today': today,
        }
        
        return request.render("due_diligence.portal_due_diligence_document", values)

    @http.route('/my/due_diligence/upload', type='http', auth="user", website=True, methods=['POST'], csrf=False)
    def portal_due_diligence_upload(self, **post):
        """Upload document from portal"""
        partner = request.env.user.partner_id
        document_type_id = int(post.get('document_type_id', 0))
        document_file = post.get('document_file')
        document_name = post.get('document_name', '')
        document_number = post.get('document_number', '')
        expiry_date = post.get('expiry_date', False)
        issue_date = post.get('issue_date', False)
        
        if not document_type_id:
            return request.redirect('/my/due_diligence?error=no_document_type')
        
        if not document_file:
            return request.redirect('/my/due_diligence?error=no_file')
        
        # Get document type
        doc_type = request.env['due.diligence.document.type'].browse(document_type_id)
        if not doc_type:
            return request.redirect('/my/due_diligence?error=invalid_type')
        
        # Create document
        vals = {
            'partner_id': partner.id,
            'document_type_id': doc_type.id,
            'name': document_name or f"{doc_type.name} - {partner.name}",
            'document_file': document_file.read(),
            'filename': document_file.filename,
            'document_number': document_number,
            'expiry_date': expiry_date,
            'issue_date': issue_date,
            'is_required': doc_type.is_required,
            'state': 'draft',
            'company_id': request.env.company.id,
        }
        
        try:
            doc = request.env['due.diligence.document'].create(vals)
            
            # Update partner status if not started
            if partner.due_diligence_status == 'not_started':
                partner.due_diligence_status = 'in_progress'
            
            return request.redirect(f'/my/due_diligence/{doc.id}?success=uploaded')
            
        except Exception as e:
            return request.redirect(f'/my/due_diligence?error=upload_failed&message={str(e)}')

    @http.route('/my/due_diligence/submit/<int:document_id>', type='http', auth="user", website=True)
    def portal_due_diligence_submit(self, document_id, **kw):
        """Submit document for verification from portal"""
        try:
            document = request.env['due.diligence.document'].browse(document_id).exists()
            if not document:
                raise MissingError("Document not found")
            
            if document.partner_id.id != request.env.user.partner_id.id:
                raise AccessError("You don't have access to this document")
            
            if document.state != 'draft':
                return request.redirect(f'/my/due_diligence/{document_id}?error=already_submitted')
            
            # PERBAIKAN: Gunakan sudo() agar portal user bisa submit
            document.sudo().action_submit()
            return request.redirect(f'/my/due_diligence/{document_id}?success=submitted')
            
        except (AccessError, MissingError):
            return request.redirect('/my/due_diligence')

    @http.route('/my/due_diligence/delete/<int:document_id>', type='http', auth="user", website=True)
    def portal_due_diligence_delete(self, document_id, **kw):
        """Delete draft document from portal"""
        try:
            document = request.env['due.diligence.document'].browse(document_id).exists()
            if not document:
                raise MissingError("Document not found")
            
            if document.partner_id.id != request.env.user.partner_id.id:
                raise AccessError("You don't have access to this document")
            
            if document.state != 'draft':
                return request.redirect(f'/my/due_diligence/{document_id}?error=cannot_delete')
            
            document.unlink()
            return request.redirect('/my/due_diligence?success=deleted')
            
        except (AccessError, MissingError):
            return request.redirect('/my/due_diligence')

    @http.route('/my/due_diligence/download/<int:document_id>', type='http', auth="user")
    def portal_due_diligence_download(self, document_id, **kw):
        """Download document file from portal"""
        try:
            document = request.env['due.diligence.document'].browse(document_id).exists()
            if not document:
                raise MissingError("Document not found")
            
            if document.partner_id.id != request.env.user.partner_id.id:
                raise AccessError("You don't have access to this document")
            
            if not document.document_file:
                return request.redirect('/my/due_diligence')
            
            # Download latest version or main document
            active_version = document.version_ids.filtered(lambda v: v.is_active)
            if active_version:
                file_data = active_version.document_file
                filename = active_version.filename or f"{document.name}.pdf"
            else:
                file_data = document.document_file
                filename = document.filename or f"{document.name}.pdf"
            
            return http.send_file(
                binary_content=file_data,
                filename=filename,
                content_type='application/pdf',
                as_attachment=True
            )
            
        except (AccessError, MissingError):
            return request.redirect('/my/due_diligence')

    @http.route('/my/due_diligence/<int:document_id>', type='http', auth="public", website=True)
    def portal_due_diligence_public(self, document_id, access_token=None, **kw):
        """Public access to document via access token (no login required)"""
        try:
            document = request.env['due.diligence.document'].browse(document_id).exists()
            if not document:
                raise MissingError("Document not found")
            
            # ✅ VALIDASI TOKEN
            if document.access_token != access_token:
                return request.redirect('/')
            
            # Get versions
            versions = document.version_ids.sorted('create_date', reverse=True)
            
            values = {
                'document': document,
                'versions': versions,
                'page_name': 'due_diligence_document',
                'is_public': True,  # Flag untuk tampilan publik
            }
            
            return request.render("due_diligence.portal_due_diligence_document", values)
            
        except (AccessError, MissingError):
            return request.redirect('/')