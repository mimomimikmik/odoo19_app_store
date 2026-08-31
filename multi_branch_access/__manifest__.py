# -*- coding: utf-8 -*-
{
    'name': 'Multi Branch Access',
    'version': '19.0.1.0',
    'category': 'Security',
    'summary': 'Log in with Site Code for Multi-Company',
    'description': """
        Add a Site Code field to the login page. Users will be automatically redirected to the company corresponding to the site code.
    """,
    'author': 'Helmi Ananda Putra',
    'depends': [
        'base',
        'web',
        'auth_signup',
        'auth_oauth',
    ],
    'data': [
        'views/res_users_view.xml',
        'views/login_template.xml',
        'views/res_company_view.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}