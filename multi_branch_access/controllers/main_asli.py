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
        
        # Ambil input kode site dari form
        site_code_input = kw.get('site_code', '').strip().upper()
        
        # Simpan site_code di session sementara
        if site_code_input:
            request.session['pending_site_code'] = site_code_input

        # Proses login standar Odoo
        response = super().web_login(*args, **kw)

        # Jika login gagal
        if not request.session.uid:
            if 'pending_site_code' in request.session:
                del request.session['pending_site_code']
            return response

        # ===================================================
        # LOGIN SUKSES - Validasi Kode Site
        # ===================================================
        try:
            user = request.env['res.users'].browse(request.session.uid)
            
            # CEK: Apakah user adalah representatif?
            # Kita gunakan field is_representative (harus ditambahkan dulu)
            is_representative = getattr(user, 'is_representative', False)
            
            # Jika user BUKAN representatif, abaikan validasi kode site
            if not is_representative:
                _logger.info(
                    "LOGIN: User %s (bukan representatif) login tanpa validasi kode site",
                    user.login
                )
                if 'pending_site_code' in request.session:
                    del request.session['pending_site_code']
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
                        "LOGIN SITE: User Representatif %s -> Kode Site %s -> Company: %s",
                        user.login, site_code, company.display_name
                    )
                    
                    if 'pending_site_code' in request.session:
                        del request.session['pending_site_code']
                    
                else:
                    # Kode site tidak valid
                    request.session.logout()
                    qcontext = {
                        'error': 'Kode Site tidak valid atau Anda tidak memiliki akses ke site tersebut.',
                        'login': kw.get('login', ''),
                        'site_code': site_code,
                    }
                    return request.render('web.login', qcontext)
                    
            else:
                # User representatif WAJIB mengisi kode site
                request.session.logout()
                qcontext = {
                    'error': 'Wajib mengisi Kode Site karena Anda adalah User Representatif.',
                    'login': kw.get('login', ''),
                }
                return request.render('web.login', qcontext)

        except Exception as e:
            _logger.error("LOGIN SITE ERROR: %s", str(e))

        return response

    def get_auth_signup_qcontext(self):
        qcontext = super().get_auth_signup_qcontext()
        
        if request.params.get('site_code'):
            qcontext['site_code'] = request.params.get('site_code')
        elif request.session.get('pending_site_code'):
            qcontext['site_code'] = request.session.get('pending_site_code')
        
        return qcontext