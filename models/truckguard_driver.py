# -*- coding: utf-8 -*-

from odoo import models, fields, api


class TruckGuardDriver(models.Model):
    _name = 'truckguard.driver'
    _description = 'TruckGuard Driver'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(string='Driver Name', required=True, tracking=True)
    email = fields.Char(string='Email')
    phone = fields.Char(string='Phone', tracking=True)
    mobile = fields.Char(string='Mobile')
    
    license_number = fields.Char(string='License Number', required=True, tracking=True)
    license_expiry = fields.Date(string='License Expiry Date', tracking=True)
    
    status = fields.Selection([
        ('available', 'Available'),
        ('on_duty', 'On Duty'),
        ('off_duty', 'Off Duty'),
        ('vacation', 'On Vacation'),
        ('inactive', 'Inactive'),
    ], string='Status', default='available', required=True, tracking=True)
    
    truck_ids = fields.One2many('truckguard.truck', 'driver_id', string='Assigned Trucks')
    truck_count = fields.Integer(string='Truck Count', compute='_compute_truck_count')
    
    hire_date = fields.Date(string='Hire Date')
    birth_date = fields.Date(string='Birth Date')
    
    address = fields.Text(string='Address')
    emergency_contact = fields.Char(string='Emergency Contact')
    emergency_phone = fields.Char(string='Emergency Phone')
    
    notes = fields.Text(string='Notes')
    active = fields.Boolean(string='Active', default=True)
    
    company_id = fields.Many2one('res.company', string='Company', 
                                  default=lambda self: self.env.company)
    
    @api.depends('truck_ids')
    def _compute_truck_count(self):
        for driver in self:
            driver.truck_count = len(driver.truck_ids)
    
    def action_view_trucks(self):
        """Open the list of trucks assigned to this driver"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Assigned Trucks',
            'res_model': 'truckguard.truck',
            'view_mode': 'list,form',
            'domain': [('driver_id', '=', self.id)],
            'context': {'default_driver_id': self.id},
        }
