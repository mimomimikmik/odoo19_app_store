# -*- coding: utf-8 -*-
import logging
from odoo import http
from odoo.http import request
from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.addons.web.controllers.utils import ensure_db

_logger = logging.getLogger(__name__)


class MultiBranchAccessHome(AuthSignupHome):
    """Override login untuk menambahkan validasi Kode Site"""

    @http.route('/web/login', type='http', auth='public', website=True, sitemap=False)
    def web_login(self, *args, **kw):
        ensure_db()
        
        # Ambil input dari form
        site_code_input = kw.get('site_code', '').strip().upper()
        is_representative_input = kw.get('is_representative', False)
        
        # Konversi ke boolean
        if isinstance(is_representative_input, str):
            is_representative_input = is_representative_input.lower() in ['true', 'on', '1', 'yes']
        
        # Simpan di session sementara
        if site_code_input:
            request.session['pending_site_code'] = site_code_input
        if is_representative_input:
            request.session['pending_is_representative'] = is_representative_input

        # Proses login standar Odoo
        response = super().web_login(*args, **kw)

        # Jika login gagal
        if not request.session.uid:
            if 'pending_site_code' in request.session:
                del request.session['pending_site_code']
            if 'pending_is_representative' in request.session:
                del request.session['pending_is_representative']
            return response

        # ===================================================
        # LOGIN SUKSES - Validasi Kode Site
        # ===================================================
        try:
            user = request.env['res.users'].browse(request.session.uid)
            
            # Ambil dari session atau dari database user
            is_representative = request.session.get('pending_is_representative', False)
            
            # Jika tidak ada di session, cek dari database
            if not is_representative:
                is_representative = getattr(user, 'is_representative', False)

            # Jika user BUKAN representatif, abaikan validasi kode site
            if not is_representative:
                _logger.info(
                    "LOGIN: User %s (bukan representatif) login tanpa validasi kode site",
                    user.login
                )
                if 'pending_site_code' in request.session:
                    del request.session['pending_site_code']
                if 'pending_is_representative' in request.session:
                    del request.session['pending_is_representative']
                return response

            # ================================================
            # USER REPRESENTATIF - WAJIB VALIDASI KODE SITE
            # ================================================
            site_code = request.session.get('pending_site_code', '')

            if site_code:
                allowed_companies = user.company_ids
                target_company = allowed_companies.filtered(
                    lambda c: c.site_code and c.site_code.upper() == site_code
                )

                if target_company:
                    company = target_company[0]
                    
                    # Set session ke company yang dipilih
                    request.session.context = dict(
                        request.session.context,
                        default_company_id=company.id,
                        allowed_company_ids=[company.id],
                        force_company=company.id,
                    )
                    
                    _logger.info(
                        "LOGIN SITE: User Representatif %s -&gt; Kode Site %s -&gt; Company: %s",
                        user.login, site_code, company.display_name
                    )
                    
                    if 'pending_site_code' in request.session:
                        del request.session['pending_site_code']
                    if 'pending_is_representative' in request.session:
                        del request.session['pending_is_representative']
                    
                else:
                    # Kode site tidak valid
                    request.session.logout()
                    qcontext = {
                        'error': 'Kode Site tidak valid atau Anda tidak memiliki akses ke site tersebut.',
                        'login': kw.get('login', ''),
                        'site_code': site_code,
                        'is_representative': is_representative,
                    }
                    return request.render('web.login', qcontext)
                    
            else:
                # User representatif WAJIB mengisi kode site
                request.session.logout()
                qcontext = {
                    'error': 'Wajib mengisi Kode Site karena Anda adalah User Representatif.',
                    'login': kw.get('login', ''),
                    'is_representative': is_representative,
                }
                return request.render('web.login', qcontext)

        except Exception as e:
            _logger.error("LOGIN SITE ERROR: %s", str(e))

        return response

    def get_auth_signup_qcontext(self):
        qcontext = super().get_auth_signup_qcontext()
        
        # Tambahkan nilai ke context untuk template
        if request.params.get('site_code'):
            qcontext['site_code'] = request.params.get('site_code')
        elif request.session.get('pending_site_code'):
            qcontext['site_code'] = request.session.get('pending_site_code')
        
        if request.params.get('is_representative'):
            qcontext['is_representative'] = request.params.get('is_representative')
        elif request.session.get('pending_is_representative'):
            qcontext['is_representative'] = request.session.get('pending_is_representative')
        
        return qcontext