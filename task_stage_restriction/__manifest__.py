{
    'name': 'Task Stage Restriction',
    'version': '19.0.1.0',
    'category': 'Project',
    'summary': 'Restrict task stage movement based on user settings',
    'description': """
        Restrict task stage movement in projects based on user settings.
        - Global user restriction (cannot move any task)
        - Task-specific restriction with allowed movers
        - Independent from visibility restrictions
    """,
    'author': 'Helmi Ananda Putra',
    'website': '~',
    'depends': ['project', 'base', 'mail'],
    'data': [
        'views/res_users_views.xml',
        'views/project_task_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}