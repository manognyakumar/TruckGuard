# -*- coding: utf-8 -*-

from odoo import models, fields, api
from .distance_helpers import DistanceHelper


class TruckGuardRoute(models.Model):
    _name = 'truckguard.route'
    _description = 'TruckGuard Route'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    # Route Identification
    name = fields.Char(string='Route Name', required=True, tracking=True)
    date = fields.Date(string='Route Date', required=True, default=fields.Date.context_today, tracking=True, help='Date when this route was/will be executed')
    
    # Route Points
    origin = fields.Char(string='Origin', required=True, tracking=True)
    destination = fields.Char(string='Destination', required=True, tracking=True)
    origin_lat = fields.Float(string='Origin Latitude', tracking=True, digits=(10, 6))
    origin_lon = fields.Float(string='Origin Longitude', tracking=True, digits=(10, 6))
    destination_lat = fields.Float(string='Destination Latitude', tracking=True, digits=(10, 6))
    destination_lon = fields.Float(string='Destination Longitude', tracking=True, digits=(10, 6))
    
    # Distance and Duration
    distance_km = fields.Float(
        string='Distance (km)', 
        compute='_compute_distance_km', 
        store=True, 
        tracking=True,
        help='Distance calculated using Haversine formula'
    )
    average_speed_kmh = fields.Float(
        string='Average Speed (km/h)', 
        default=60, 
        tracking=True,
        help='Average speed for duration calculation'
    )
    estimated_duration_hours = fields.Float(
        string='Estimated Duration (hours)', 
        compute='_compute_estimated_duration', 
        store=True, 
        tracking=True
    )
    
    # Route Characteristics
    route_type = fields.Selection([
        ('highway', 'Highway'),
        ('urban', 'Urban'),
        ('mixed', 'Mixed'),
    ], string='Route Type', default='mixed', tracking=True)
    
    toll_cost_aed = fields.Float(string='Toll Cost (AED)', tracking=True, help='Toll fees in AED')
    
    average_traffic = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ], string='Average Traffic', default='medium', tracking=True)
    
    hazmat_approved = fields.Boolean(
        string='Hazmat Approved', 
        default=False, 
        tracking=True,
        help='Route approved for hazardous materials'
    )
    
    # Environmental Impact
    co2_emissions_kg = fields.Float(
        string='CO₂ Emissions (kg)', 
        compute='_compute_co2_emissions', 
        store=True, 
        tracking=True,
        help='Estimated CO₂ emissions based on distance'
    )
    
    # Additional fields
    active = fields.Boolean(string='Active', default=True)
    notes = fields.Text(string='Notes')
    
    # Relations
    vehicle_id = fields.Many2one('fleet.vehicle', string='Assigned Vehicle', tracking=True, help='Primary vehicle assigned to this route')
    cargo_ids = fields.One2many('truckguard.cargo', 'route_id', string='Cargo Items')
    cargo_count = fields.Integer(string='Cargo Count', compute='_compute_cargo_count')
    
    @api.depends('origin_lat', 'origin_lon', 'destination_lat', 'destination_lon')
    def _compute_distance_km(self):
        """Calculate distance using Haversine formula"""
        for route in self:
            if all([route.origin_lat, route.origin_lon, route.destination_lat, route.destination_lon]):
                route.distance_km = DistanceHelper.haversine(
                    route.origin_lat, route.origin_lon,
                    route.destination_lat, route.destination_lon
                )
            else:
                route.distance_km = 0.0
    
    @api.depends('distance_km', 'average_speed_kmh')
    def _compute_estimated_duration(self):
        """Calculate estimated duration based on distance and average speed"""
        for route in self:
            if route.distance_km and route.average_speed_kmh:
                route.estimated_duration_hours = route.distance_km / route.average_speed_kmh
            else:
                route.estimated_duration_hours = 0.0
    
    @api.depends('distance_km')
    def _compute_co2_emissions(self):
        """Calculate CO₂ emissions based on distance (average truck emission: 0.8 kg CO₂ per km)"""
        for route in self:
            if route.distance_km:
                # Average truck CO₂ emission: ~0.8 kg per km
                route.co2_emissions_kg = route.distance_km * 0.8
            else:
                route.co2_emissions_kg = 0.0
    
    @api.depends('cargo_ids')
    def _compute_cargo_count(self):
        """Count cargo items for this route"""
        for route in self:
            route.cargo_count = len(route.cargo_ids)
    
    def action_view_cargo(self):
        """View cargo items for this route"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Cargo Items',
            'res_model': 'truckguard.cargo',
            'view_mode': 'list,form',
            'domain': [('route_id', '=', self.id)],
            'context': {'default_route_id': self.id},
        }
