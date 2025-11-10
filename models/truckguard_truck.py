# -*- coding: utf-8 -*-

from odoo import models, fields, api


class TruckGuardTruck(models.Model):
    _name = 'truckguard.truck'
    _description = 'TruckGuard Truck'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(string='Truck Name', required=True, tracking=True)
    license_plate = fields.Char(string='License Plate', required=True, tracking=True)
    vin = fields.Char(string='VIN Number', help='Vehicle Identification Number')
    make = fields.Char(string='Make', tracking=True)
    model = fields.Char(string='Model', tracking=True)
    year = fields.Integer(string='Year')
    color = fields.Char(string='Color')
    
    status = fields.Selection([
        ('active', 'Active'),
        ('maintenance', 'Maintenance'),
        ('inactive', 'Inactive'),
        ('retired', 'Retired'),
    ], string='Status', default='active', required=True, tracking=True)
    
    driver_id = fields.Many2one('truckguard.driver', string='Assigned Driver', tracking=True)
    
    odometer = fields.Float(string='Odometer Reading', help='Current odometer reading in miles/km')
    fuel_type = fields.Selection([
        ('diesel', 'Diesel'),
        ('gasoline', 'Gasoline'),
        ('electric', 'Electric'),
        ('hybrid', 'Hybrid'),
    ], string='Fuel Type')
    
    # Capacity and compliance for permits
    capacity_kg = fields.Float(string='Max Capacity (kg)', help='Maximum cargo capacity in kilograms')
    compliance_score = fields.Float(string='Compliance Score %', default=100.0, 
                                    help='Compliance score percentage (0-100)')
    co2_per_km = fields.Float(string='CO2 per KM', default=0.25, 
                              help='CO2 emissions per kilometer')
    
    acquisition_date = fields.Date(string='Acquisition Date')
    last_service_date = fields.Date(string='Last Service Date')
    next_service_date = fields.Date(string='Next Service Date')
    
    notes = fields.Text(string='Notes')
    active = fields.Boolean(string='Active', default=True)
    
    company_id = fields.Many2one('res.company', string='Company', 
                                  default=lambda self: self.env.company)
    
    @api.depends('name', 'license_plate')
    def _compute_display_name(self):
        for truck in self:
            truck.display_name = f"{truck.name} [{truck.license_plate}]"
