# -*- coding: utf-8 -*-

from odoo import models, fields, api


class TruckGuardCargo(models.Model):
    _name = 'truckguard.cargo'
    _description = 'TruckGuard Cargo Item'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'route_id, sequence, id'

    name = fields.Char(string='Cargo Description', required=True, tracking=True)
    sequence = fields.Integer(string='Sequence', default=10)
    
    # Link to vehicle
    vehicle_id = fields.Many2one('fleet.vehicle', string='Assigned Vehicle', tracking=True, ondelete='set null')
    vehicle_name = fields.Char(string='Vehicle', related='vehicle_id.name', store=True, readonly=True)
    
    # Link to route
    route_id = fields.Many2one('truckguard.route', string='Assigned Route', tracking=True, ondelete='set null')
    route_name = fields.Char(string='Route Name', related='route_id.name', store=True, readonly=True)
    
    # Cargo details
    cargo_type = fields.Selection([
        ('general', 'General Cargo'),
        ('hazardous', 'Hazardous Material'),
        ('refrigerated', 'Refrigerated'),
        ('fragile', 'Fragile'),
        ('oversized', 'Oversized'),
    ], string='Cargo Type', default='general', required=True, tracking=True)
    
    weight = fields.Float(string='Weight (kg)', tracking=True)
    volume = fields.Float(string='Volume (m³)', tracking=True)
    quantity = fields.Integer(string='Quantity', default=1, tracking=True)
    unit = fields.Char(string='Unit', default='pcs')
    
    # Status
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, tracking=True)
    
    # Additional info
    pickup_location = fields.Char(string='Pickup Location')
    delivery_location = fields.Char(string='Delivery Location')
    special_instructions = fields.Text(string='Special Instructions')
    notes = fields.Text(string='Notes')
    
    active = fields.Boolean(string='Active', default=True)
    
    @api.onchange('route_id')
    def _onchange_route_id(self):
        """Auto-fill pickup and delivery locations from route"""
        if self.route_id:
            if not self.pickup_location:
                self.pickup_location = self.route_id.origin
            if not self.delivery_location:
                self.delivery_location = self.route_id.destination
