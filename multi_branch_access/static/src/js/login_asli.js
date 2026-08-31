odoo.define('multi_branch_access.login', function (require) {
    "use strict";

    var core = require('web.core');
    var Widget = require('web.Widget');

    var LoginWidget = Widget.extend({
        start: function () {
            this._super.apply(this, arguments);
            this._addSiteCodeField();
            this._handleLoginSubmit();
        },

        _addSiteCodeField: function () {
            var self = this;
            setTimeout(function () {
                var $loginForm = $('form.oe_login_form');
                
                if ($loginForm.length) {
                    if ($loginForm.find('.field-site_code').length) {
                        return;
                    }

                    var $loginButtons = $loginForm.find('.oe_login_buttons');
                    
                    if ($loginButtons.length) {
                        var $field = $(
                            '<div class="mb-3 field-site_code">' +
                                '<label for="site_code" class="form-label">Kode Site</label>' +
                                '<input type="text" ' +
                                       'name="site_code" ' +
                                       'id="site_code" ' +
                                       'class="form-control" ' +
                                       'placeholder="Masukkan Kode Site (contoh: 211)" ' +
                                       'autocomplete="off" ' +
                                       'style="text-transform: uppercase; letter-spacing: 2px; font-weight: bold;"/>' +
                                '<div class="form-text text-muted small mt-1">' +
                                    '<i class="fa fa-info-circle"></i> ' +
                                    'Khusus User Representatif. Biarkan kosong jika bukan representatif.' +
                                '</div>' +
                            '</div>'
                        );

                        $field.insertBefore($loginButtons);
                    }
                }
            }, 100);
        },

        _handleLoginSubmit: function () {
            var self = this;
            $(document).on('submit', 'form.oe_login_form', function (e) {
                var $form = $(this);
                var $siteCode = $form.find('#site_code');
                var $login = $form.find('#login');
                var $password = $form.find('#password');
                
                // Cek apakah user mencoba login
                // Kita tidak bisa validasi di sini karena belum tahu user type
                // Biarkan server yang memvalidasi
            });
        }
    });

    $(document).ready(function () {
        var loginWidget = new LoginWidget();
        loginWidget.appendTo($('body'));
    });

    return LoginWidget;
});