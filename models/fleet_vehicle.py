# -*- coding: utf-8 -*-

from odoo import models, fields, api


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    # Vehicle Identification (extending built-in fields)
    manufacturer = fields.Char(string='Manufacturer', help='Brand or make of the vehicle')
    
    # Capacity and Usage
    capacity_kg = fields.Float(string='Max Capacity (kg)', 
                               help='Maximum cargo weight capacity in kilograms')
    fuel_consumption_per_100km = fields.Float(string='Fuel Consumption (L/100km)', 
                                              help='Average fuel consumption, liters per 100 km')
    co2_per_km = fields.Float(string='CO₂ per KM', 
                              compute='_compute_co2_per_km', 
                              store=True,
                              help='Computed CO₂ emission per km based on fuel type and consumption')
    compliance_score = fields.Float(string='Compliance Score (%)', 
                                    default=100.0,
                                    help='Rating based on permit compliance and violations')
    
    # Operational Data
    warehouse_id = fields.Many2one('stock.warehouse', 
                                   string='Warehouse/Depot',
                                   help='Main warehouse or depot where vehicle is assigned')
    operational_status = fields.Selection([
        ('available', 'Available'),
        ('in_use', 'In Use'),
        ('maintenance', 'Under Maintenance'),
        ('inactive', 'Inactive'),
    ], string='Operational Status', default='available',
       help='Current operational state of the vehicle')
    last_maintenance_date = fields.Date(string='Last Maintenance Date',
                                        help='Date of last maintenance or service')
    maintenance_status = fields.Selection([
        ('ok', 'OK'),
        ('due', 'Due'),
        ('overdue', 'Overdue'),
    ], string='Maintenance Status', default='ok', 
       compute='_compute_maintenance_status', 
       store=True,
       help='Current maintenance state')
    
    # Usage Statistics (for journey tracking)
    trip_count = fields.Integer(string='Total Trips', default=0,
                                help='Total number of trips/permits completed')
    total_distance = fields.Float(string='Total Distance (km)', default=0.0,
                                  help='Cumulative distance traveled')
    total_co2 = fields.Float(string='Total CO₂ Emissions (kg)', default=0.0,
                            help='Cumulative CO₂ emissions from all trips')
    
    # Computed field for inspection count
    inspection_count = fields.Integer(string='Inspection Count',
                                     compute='_compute_inspection_count',
                                     help='Total number of inspections recorded')
    
    # Links to related records
    permit_ids = fields.One2many('transport.permit', 'vehicle_id', string='Transport Permits')
    inspection_ids = fields.One2many('truckguard.truck.inspection', 
                                     'vehicle_id', 
                                     string='Inspections')
    
    # Optional Monitoring
    notes = fields.Text(string='Additional Notes', help='Additional remarks or comments')
    
    @api.depends('fuel_type', 'fuel_consumption_per_100km')
    def _compute_co2_per_km(self):
        """
        Compute CO2 emissions based on fuel type and consumption.
        CO2 emission factors (kg CO2 per liter):
        - Diesel: 2.68 kg CO2/L
        - Gasoline: 2.31 kg CO2/L
        - Electric: 0 kg CO2/L
        - Hybrid: 1.5 kg CO2/L (average)
        """
        emission_factors = {
            'diesel': 2.68,
            'gasoline': 2.31,
            'electric': 0.0,
            'hybrid': 1.5,
        }
        
        for vehicle in self:
            if vehicle.fuel_type and vehicle.fuel_consumption_per_100km:
                factor = emission_factors.get(vehicle.fuel_type, 2.5)  # default 2.5
                # CO2 per km = (consumption per 100km / 100) * emission factor
                vehicle.co2_per_km = (vehicle.fuel_consumption_per_100km / 100) * factor
            else:
                vehicle.co2_per_km = 0.0
    
    @api.depends('inspection_ids')
    def _compute_inspection_count(self):
        """Compute the total number of inspections for this vehicle."""
        for vehicle in self:
            vehicle.inspection_count = len(vehicle.inspection_ids)
    
    @api.depends('last_maintenance_date')
    def _compute_maintenance_status(self):
        """
        Compute maintenance status based on last maintenance date.
        - OK: Last maintenance within 90 days
        - Due: Last maintenance 90-120 days ago
        - Overdue: Last maintenance more than 120 days ago
        """
        from datetime import datetime, timedelta
        today = fields.Date.today()
        
        for vehicle in self:
            if vehicle.last_maintenance_date:
                days_since = (today - vehicle.last_maintenance_date).days
                if days_since <= 90:
                    vehicle.maintenance_status = 'ok'
                elif days_since <= 120:
                    vehicle.maintenance_status = 'due'
                else:
                    vehicle.maintenance_status = 'overdue'
            else:
                vehicle.maintenance_status = 'ok'
