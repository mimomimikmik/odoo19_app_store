{
    'name': 'User Restrictions for Projects and Tasks',
    'version': '19.0.1.0',
    'category': 'Project',
    'summary': 'Restrict visibility of projects and tasks based on user permissions',
    'description': """
        This module limits visibility of project and task records based on user permissions.
    """,
    'author': 'Helmi Ananda Putra',
    'website': '~',
    'depends': ['project', 'base', 'mail'],
    'data': [
        'security/project_task_access_security.xml',
        'views/res_users_views.xml',
        'views/project_views.xml',
        'views/task_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}