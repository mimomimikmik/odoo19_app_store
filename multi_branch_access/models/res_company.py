# -*- coding: utf-8 -*-
from odoo import fields, models

class ResCompany(models.Model):
    _inherit = 'res.company'

    site_code = fields.Char(
        string='Kode Site',
        help='Kode unik untuk mengidentifikasi site/cabang ini. Digunakan untuk login.',
        copy=False,
    )