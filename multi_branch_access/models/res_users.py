# -*- coding: utf-8 -*-
from odoo import fields, models

class ResUsers(models.Model):
    _inherit = 'res.users'

    is_representative = fields.Boolean(
        string='User Representatif',
        help='Centang jika user ini adalah representatif yang harus login dengan Kode Site.',
        default=False,
    )