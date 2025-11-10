# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class CO2ReportWizard(models.TransientModel):
    """
    CO2 Emissions Report Wizard
    
    Purpose: Generate CO2 emissions reports from routes and cargo
    - Aggregates CO2 data from routes (by vehicle, driver, trip)
    - Pulls cargo weight data for emissions calculation
    - Supports filtering by date range, vehicle, and driver
    """
    _name = 'truckguard.co2_report_wizard'
    _description = 'CO2 Emissions Report Wizard'

    date_from = fields.Date(string='From Date', required=True, default=lambda self: fields.Date.today().replace(day=1))
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.today())
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', help='Filter by specific vehicle')
    driver_id = fields.Many2one('hr.employee', string='Driver', help='Filter by specific driver')
    group_by = fields.Selection([
        ('day', 'By Day'),
        ('month', 'By Month'),
        ('vehicle', 'By Vehicle'),
        ('driver', 'By Driver'),
        ('route', 'By Route')
    ], string='Group By', default='month', required=True)
    
    # Computed fields for report
    total_distance = fields.Float(string='Total Distance (km)', compute='_compute_report_data')
    total_co2 = fields.Float(string='Total CO2 Emissions (kg)', compute='_compute_report_data')
    total_cargo_weight = fields.Float(string='Total Cargo Weight (kg)', compute='_compute_report_data')
    avg_co2_per_km = fields.Float(string='Avg CO2/km (kg)', compute='_compute_report_data')
    route_ids = fields.Many2many('truckguard.route', string='Routes', compute='_compute_report_data')
    cargo_ids = fields.Many2many('truckguard.cargo', string='Cargo', compute='_compute_report_data')

    @api.depends('date_from', 'date_to', 'vehicle_id', 'driver_id')
    def _compute_report_data(self):
        for wizard in self:
            # Build domain for routes
            route_domain = [
                ('date', '>=', wizard.date_from),
                ('date', '<=', wizard.date_to)
            ]
            if wizard.vehicle_id:
                route_domain.append(('vehicle_id', '=', wizard.vehicle_id.id))
            
            routes = self.env['truckguard.route'].search(route_domain)
            wizard.route_ids = routes
            
            # Calculate totals from routes
            wizard.total_distance = sum(routes.mapped('distance_km') or [0])
            wizard.total_co2 = sum(routes.mapped('co2_emissions_kg') or [0])
            
            # Calculate average CO2 per km
            wizard.avg_co2_per_km = (wizard.total_co2 / wizard.total_distance) if wizard.total_distance > 0 else 0
            
            # Get cargo linked to these routes
            cargo_ids = self.env['truckguard.cargo'].search([
                ('route_id', 'in', routes.ids)
            ])
            wizard.cargo_ids = cargo_ids
            wizard.total_cargo_weight = sum(cargo_ids.mapped('weight') or [0])

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_from and record.date_to and record.date_from > record.date_to:
                raise UserError(_('From date must be before to date'))

    def action_view_report(self):
        """Generate CO2 emissions report and show in tree/graph view"""
        self.ensure_one()
        route_domain = [
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to)
        ]
        if self.vehicle_id:
            route_domain.append(('truck_id', '=', self.vehicle_id.id))

        # Define grouping based on selection
        groupby = []
        if self.group_by == 'day':
            groupby.append('date:day')
        elif self.group_by == 'month':
            groupby.append('date:month')
        elif self.group_by == 'vehicle':
            groupby.append('truck_id')
        elif self.group_by == 'driver':
            groupby.append('driver_id')
        elif self.group_by == 'route':
            groupby.append('name')

        # Return action to show tree/graph view
        return {
            'name': _('CO₂ Emissions Report'),
            'type': 'ir.actions.act_window',
            'res_model': 'truckguard.route',
            'view_mode': 'graph,tree',
            'domain': route_domain,
            'context': {
                'group_by': groupby,
            }
        }

    def action_print_report(self):
        """Generate PDF report with CO2 emissions data"""
        self.ensure_one()
        return self.env.ref('truckguard.action_report_co2_emissions').report_action(self)
