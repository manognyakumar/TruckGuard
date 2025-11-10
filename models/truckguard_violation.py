# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime, timedelta

class TruckguardViolation(models.Model):
    _name = 'truckguard.violation'
    _description = 'Violation Record'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc'

    name = fields.Char(string='Reference', required=True, copy=False, 
                      readonly=True, default=lambda self: _('New'))
    date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    driver_id = fields.Many2one('hr.employee', string='Driver', required=True)
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle')
    route_id = fields.Many2one('truckguard.route', string='Route')
    
    # NEW FIELD: Trip/Permit Reference (Table 1 linking to permits)
    # Using generic reference field - will link to trip model once permits team creates it
    trip_ref_model = fields.Char(
        string='Trip Model',
        default='truckguard.trip',
        help='Model name for the trip/permit (e.g., truckguard.trip, transport.permit)',
    )
    trip_ref_id = fields.Integer(
        string='Trip Reference ID',
        help='ID of the trip/permit record in the referenced model',
    )
    
    category = fields.Selection([
        ('driver_fines', 'Driver: Fines'),
        ('driver_accidents', 'Driver: Accidents'),
        ('driver_weight', 'Driver: Weight Regulations'),
        ('driver_other', 'Driver: Other'),
        ('vehicle_co2', 'Vehicle: CO₂ Emissions'),
        ('vehicle_servicing', 'Vehicle: Servicing')
    ], string='Violation Category', required=True, tracking=True)
    
    # NEW FIELD: Violation Severity
    violation_severity = fields.Selection([
        ('minor', 'Minor - 1-3 points'),
        ('moderate', 'Moderate - 5-8 points'),
        ('severe', 'Severe - 10-15 points'),
        ('critical', 'Critical - 15+ points'),
    ], string='Severity Level', default='moderate', tracking=True)
    
    # NEW FIELD: Link to Driver Aggregation
    driver_aggregation_id = fields.Many2one(
        'truckguard.violations.aggregation',
        string='Driver Aggregation Record',
        compute='_compute_driver_aggregation',
        store=True,
        help='Auto-link to driver aggregation for scoring',
    )
    
    # NEW FIELD: Fine Amount
    fine_amount_aed = fields.Float(
        string='Associated Fine (AED)',
        help='Fine amount to be deducted from payroll',
        tracking=True,
    )
    
    # NEW FIELD: Accounting Invoice Link
    accounting_invoice_id = fields.Many2one(
        'account.move',
        string='Linked Invoice',
        readonly=True,
        help='Auto-generated invoice for accounting',
    )
    
    description = fields.Text(string='Description', required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('reported', 'Reported'),
        ('under_review', 'Under Review'),
        ('resolved', 'Resolved'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', tracking=True)

    @api.depends('driver_id')
    def _compute_driver_aggregation(self):
        """Link violation to driver aggregation record"""
        for record in self:
            if record.driver_id:
                agg = self.env['truckguard.violations.aggregation'].search(
                    [('driver_id', '=', record.driver_id.id)],
                    limit=1
                )
                if not agg:
                    agg = self.env['truckguard.violations.aggregation'].create(
                        {'driver_id': record.driver_id.id}
                    )
                record.driver_aggregation_id = agg
            else:
                record.driver_aggregation_id = None

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('truckguard.violation') or _('New')
        
        records = super(TruckguardViolation, self).create(vals_list)
        
        # Refresh driver aggregation and generate fines for created violations
        for record in records:
            if record.driver_id and record.driver_aggregation_id:
                record.driver_aggregation_id._compute_violation_score()
            
            # Generate fine if configured
            if record.category in ['driver_fines', 'driver_weight', 'vehicle_servicing']:
                record._generate_accounting_fine()
        
        return records

    @api.depends('category')
    def _onchange_category_set_severity(self):
        """Auto-set severity based on category"""
        severity_mapping = {
            'driver_fines': 'moderate',
            'driver_accidents': 'severe',
            'driver_weight': 'moderate',
            'driver_other': 'minor',
            'vehicle_co2': 'moderate',
            'vehicle_servicing': 'moderate',
        }
        self.violation_severity = severity_mapping.get(self.category, 'moderate')

    def _generate_accounting_fine(self):
        """
        Generate accounting invoice for violation fine
        
        Integration with Accounting module:
        - Creates fine line
        - Links to driver
        - Triggers payroll deduction
        """
        for record in self:
            if record.accounting_invoice_id:
                continue
            
            # Determine fine amount based on category
            fine_mapping = {
                'driver_fines': 500,           # AED for traffic fines
                'driver_weight': 1000,         # AED for weight violations
                'vehicle_servicing': 300,      # AED for maintenance failures
            }
            
            fine_amount = fine_mapping.get(record.category, 0)
            
            if fine_amount > 0:
                record.fine_amount_aed = fine_amount
                # Note: Actual invoice creation will be handled by accounting team
                # record.accounting_invoice_id = ... (to be implemented by accounting)

    def action_report(self):
        self.write({'state': 'reported'})

    def action_review(self):
        self.write({'state': 'under_review'})

    def action_resolve(self):
        """Resolve violation and trigger penalty workflows"""
        for record in self:
            record.write({'state': 'resolved'})
            # Trigger accounting fine generation
            record._generate_accounting_fine()

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})
    
    def get_trip_violations(self, trip_ref_id):
        """
        Utility: Get all violations for a specific trip
        
        Used by: Permit predictor to check for violations during specific trip
        """
        return self.search([
            ('trip_ref_id', '=', trip_ref_id),
            ('state', '!=', 'cancelled'),
        ])