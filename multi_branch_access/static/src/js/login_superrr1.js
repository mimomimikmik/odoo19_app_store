odoo.define('multi_branch_access.login', function (require) {
    "use strict";

    var Widget = require('web.Widget');

    var LoginWidget = Widget.extend({
        start: function () {
            this._super.apply(this, arguments);
            this._addSiteCodeField();
            this._setupToggleFunction();
        },

        _addSiteCodeField: function () {
            var self = this;
            setTimeout(function () {
                var $loginForm = $('form.oe_login_form');
                
                if ($loginForm.length) {
                    // Cek apakah field sudah ada
                    if ($loginForm.find('.field-is_representative').length) {
                        return;
                    }

                    // Cari posisi sebelum tombol login
                    var $loginButtons = $loginForm.find('.oe_login_buttons');
                    
                    if ($loginButtons.length) {
                        // Buat HTML field
                        var $field = $(
                            '<div class="mb-3 form-check field-is_representative">' +
                                '<input type="checkbox" ' +
                                       'name="is_representative" ' +
                                       'id="is_representative" ' +
                                       'class="form-check-input" ' +
                                       'onclick="window.toggleSiteCodeField()"/>' +
                                '<label for="is_representative" class="form-check-label">' +
                                    '<strong>User Representatif</strong>' +
                                    '<span class="text-muted small d-block">' +
                                        '<i class="fa fa-info-circle"></i> ' +
                                        'Centang jika Anda adalah user representatif yang harus login dengan Kode Site.' +
                                    '</span>' +
                                '</label>' +
                            '</div>' +
                            '<div class="mb-3 field-site_code" ' +
                                 'id="site_code_container" ' +
                                 'style="display: none;">' +
                                '<label for="site_code" class="form-label">' +
                                    'Kode Site <span class="text-danger">*</span>' +
                                '</label>' +
                                '<input type="text" ' +
                                       'name="site_code" ' +
                                       'id="site_code" ' +
                                       'class="form-control" ' +
                                       'placeholder="Masukkan Kode Site (contoh: 211)" ' +
                                       'autocomplete="off" ' +
                                       'style="text-transform: uppercase; letter-spacing: 2px; font-weight: bold;"/>' +
                                '<div class="form-text text-muted small mt-1">' +
                                    '<i class="fa fa-info-circle"></i> ' +
                                    'Masukkan Kode Site yang telah diberikan oleh administrator.' +
                                '</div>' +
                            '</div>' +
                            '<style>' +
                                '.field-is_representative {' +
                                    'padding: 8px 0;' +
                                    'border-bottom: 1px solid #e9ecef;' +
                                    'margin-bottom: 15px !important;' +
                                '}' +
                                '.field-is_representative .form-check-label {' +
                                    'cursor: pointer;' +
                                '}' +
                                '.field-is_representative .form-check-input {' +
                                    'margin-top: 5px;' +
                                    'width: 18px;' +
                                    'height: 18px;' +
                                    'cursor: pointer;' +
                                '}' +
                                '.field-is_representative .form-check-label strong {' +
                                    'font-size: 1rem;' +
                                '}' +
                                '.field-is_representative .form-check-label .text-muted {' +
                                    'font-weight: normal;' +
                                    'font-size: 0.85rem;' +
                                    'margin-top: 2px;' +
                                '}' +
                                '#site_code_container {' +
                                    'animation: fadeIn 0.3s ease-in-out;' +
                                '}' +
                                '@keyframes fadeIn {' +
                                    'from { opacity: 0; transform: translateY(-10px); }' +
                                    'to { opacity: 1; transform: translateY(0); }' +
                                '}' +
                                '#site_code_container .text-danger {' +
                                    'font-weight: bold;' +
                                '}' +
                            '</style>'
                        );

                        $field.insertBefore($loginButtons);
                        
                        // Setup toggle function di window
                        self._setupToggleFunction();
                        
                        // Cek initial state
                        setTimeout(function() {
                            var checkbox = document.getElementById('is_representative');
                            var container = document.getElementById('site_code_container');
                            var input = document.getElementById('site_code');
                            
                            if (checkbox && checkbox.checked) {
                                container.style.display = 'block';
                                input.setAttribute('required', 'required');
                            }
                        }, 50);
                    }
                }
            }, 100);
        },

        _setupToggleFunction: function () {
            // Definisikan fungsi toggle di window agar bisa diakses dari onclick
            window.toggleSiteCodeField = function() {
                var checkbox = document.getElementById('is_representative');
                var container = document.getElementById('site_code_container');
                var input = document.getElementById('site_code');
                
                if (checkbox && checkbox.checked) {
                    container.style.display = 'block';
                    input.setAttribute('required', 'required');
                    setTimeout(function() {
                        input.focus();
                    }, 100);
                } else {
                    container.style.display = 'none';
                    input.removeAttribute('required');
                    input.value = '';
                }
            };
        }
    });

    $(document).ready(function () {
        var loginWidget = new LoginWidget();
        loginWidget.appendTo($('body'));
    });

    return LoginWidget;
});