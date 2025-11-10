# -*- coding: utf-8 -*-

from odoo import models, fields

class FleetVehicleModel(models.Model):
    _inherit = 'fleet.vehicle.model'
    
    # Add 'truck' option and remove 'bike' by overriding
    # Note: We need to completely override to remove 'bike'
    vehicle_type = fields.Selection(
        selection=[('car', 'Car'), ('truck', 'Truck')], 
        default='truck', 
        required=True, 
        tracking=True,
        string='Vehicle Type'
    )

