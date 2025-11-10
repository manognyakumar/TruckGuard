# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request


class TruckGuardController(http.Controller):

    @http.route('/truckguard', type='http', auth='user', website=True)
    def index(self, **kw):
        """Main TruckGuard dashboard"""
        trucks = request.env['truckguard.truck'].search([])
        drivers = request.env['truckguard.driver'].search([])
        
        return request.render('truckguard.dashboard', {
            'trucks': trucks,
            'drivers': drivers,
        })
    
    @http.route('/truckguard/truck/<int:truck_id>', type='http', auth='user', website=True)
    def truck_detail(self, truck_id, **kw):
        """Truck detail page"""
        truck = request.env['truckguard.truck'].browse(truck_id)
        if not truck.exists():
            return request.not_found()
        
        return request.render('truckguard.truck_detail', {
            'truck': truck,
        })
