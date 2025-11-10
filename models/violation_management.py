# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ViolationCategory(models.Model):
    """Master data for violation categories/sections"""
    _name = 'truckguard.violation.category'
    _description = 'Violation Category/Section'
    _order = 'sequence, name'
    
    name = fields.Char(string='Category Name', required=True)
    code = fields.Char(string='Category Code', required=True)
    description = fields.Text(string='Description')
    sequence = fields.Integer(string='Sequence', default=10)
    fine_amount = fields.Float(string='Default Fine Amount (AED)', 
                               help='Default fine amount for this category')
    severity = fields.Selection([
        ('minor', 'Minor'),
        ('moderate', 'Moderate'),
        ('major', 'Major'),
        ('severe', 'Severe'),
        ('critical', 'Critical'),
    ], string='Severity', required=True, default='minor')
    
    active = fields.Boolean(string='Active', default=True)
    color = fields.Integer(string='Color Index')
    
    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Category code must be unique!')
    ]


class ViolationRecord(models.Model):
    """Violation records linked to inspections"""
    _name = 'truckguard.violation.record'
    _description = 'Violation Record'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'violation_date desc, id desc'
    
    name = fields.Char(string='Violation Reference', required=True, 
                      copy=False, readonly=True, default='New')
    
    # Links
    inspection_id = fields.Many2one('truckguard.truck.inspection', string='Inspection',
                                    required=True, ondelete='cascade', tracking=True)
    permit_id = fields.Many2one('transport.permit', string='Permit',
                               related='inspection_id.permit_id', 
                               store=True, readonly=True)
    trip_id = fields.Many2one('transport.permit', string='Trip/Permit ID',
                             help='Link to trip/permit for traceability')
    
    # Violation Details
    category_id = fields.Many2one('truckguard.violation.category', 
                                 string='Violation Category', 
                                 required=True, tracking=True)
    violation_section = fields.Selection([
        ('driver_fines', 'Driver Fines'),
        ('accidents', 'Accidents'),
        ('weight_violations', 'Weight Violations'),
        ('vehicle_servicing', 'Vehicle Servicing'),
        ('documentation', 'Documentation'),
        ('safety_equipment', 'Safety Equipment'),
        ('route_deviation', 'Route Deviation'),
        ('time_violation', 'Time Violation'),
        ('cargo_handling', 'Cargo Handling'),
        ('other', 'Other'),
    ], string='Violation Section', required=True, tracking=True)
    
    violation_date = fields.Datetime(string='Violation Date', 
                                    default=fields.Datetime.now,
                                    required=True, tracking=True)
    
    # Vehicle & Driver
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle',
                                related='inspection_id.vehicle_id',
                                store=True, readonly=True)
    driver_id = fields.Many2one(related='inspection_id.driver_id',
                               string='Driver', readonly=True, store=True)
    
    # Inspector
    inspector_id = fields.Many2one('hr.employee', string='Inspector',
                                  domain=[('is_inspector', '=', True)],
                                  required=True, tracking=True)
    inspector_comments = fields.Text(string='Inspector Comments', 
                                    help='Detailed comments from inspector')
    
    # Violation Severity & Fine
    severity = fields.Selection(related='category_id.severity', 
                               string='Severity', readonly=True, store=True)
    violation_points = fields.Integer(string='Violation Points', 
                                     compute='_compute_violation_points',
                                     store=True,
                                     help='Points added to driver record')
    fine_amount = fields.Float(string='Fine Amount (AED)', 
                              compute='_compute_fine_amount',
                              store=True)
    
    # Fine Management
    fine_id = fields.Many2one('truckguard.driver.fine', string='Driver Fine Record',
                             readonly=True, help='Linked fine record in accounting')
    fine_status = fields.Selection(related='fine_id.state', 
                                  string='Fine Status', readonly=True)
    
    # Status
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('posted', 'Posted to Accounting'),
        ('resolved', 'Resolved'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, tracking=True)
    
    resolved_date = fields.Datetime(string='Resolution Date',
                                   readonly=True, tracking=True,
                                   help='Date when violation was marked as resolved')
    
    color = fields.Integer(string='Color Index', help='Color for kanban view')
    
    # Evidence
    photos = fields.Many2many('ir.attachment', string='Photo Evidence',
                             help='Photos documenting the violation')
    
    notes = fields.Text(string='Additional Notes')
    active = fields.Boolean(string='Active', default=True)
    company_id = fields.Many2one('res.company', string='Company',
                                 default=lambda self: self.env.company)
    
    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('truckguard.violation.record') or 'New'
        return super(ViolationRecord, self).create(vals)
    
    @api.depends('severity')
    def _compute_violation_points(self):
        """Calculate violation points based on severity"""
        severity_points = {
            'minor': 2,
            'moderate': 5,
            'major': 10,
            'severe': 15,
            'critical': 25,
        }
        for record in self:
            record.violation_points = severity_points.get(record.severity, 0)
    
    @api.depends('category_id', 'severity')
    def _compute_fine_amount(self):
        """Compute fine amount based on category and severity"""
        for record in self:
            if record.category_id:
                record.fine_amount = record.category_id.fine_amount
            else:
                record.fine_amount = 0.0
    
    def action_confirm(self):
        """Confirm violation and create fine record"""
        for record in self:
            record.write({'state': 'confirmed'})
            # Update driver violation points (will be used in risk predictor - Table 2)
            if record.driver_id and record.driver_id.employee_id:
                record.driver_id.employee_id.violations_count += 1
    
    def action_post_to_accounting(self):
        """Create fine record in accounting module"""
        for record in self:
            if not record.fine_id and record.fine_amount > 0:
                # Get driver's employee record for fine
                if not record.driver_id or not record.driver_id.employee_id:
                    raise ValidationError('Driver must have an employee record to create fine!')
                
                fine_vals = {
                    'name': f'Violation Fine - {record.name}',
                    'driver_id': record.driver_id.id,
                    'employee_id': record.driver_id.employee_id.id,
                    'fine_date': record.violation_date.date() if record.violation_date else fields.Date.today(),
                    'amount': record.fine_amount,
                    'severity': record.severity,
                    'violation_type': dict(record._fields['violation_section'].selection).get(record.violation_section),
                    'description': f"""
Violation Reference: {record.name}
Inspection: {record.inspection_id.name}
Category: {record.category_id.name}
Section: {dict(record._fields['violation_section'].selection).get(record.violation_section)}
Inspector Comments: {record.inspector_comments or 'N/A'}
                    """,
                }
                
                fine = self.env['truckguard.driver.fine'].create(fine_vals)
                record.fine_id = fine.id
                record.state = 'posted'
    
    def action_resolve(self):
        """Mark violation as resolved"""
        self.write({
            'state': 'resolved',
            'resolved_date': fields.Datetime.now()
        })
    
    def action_cancel(self):
        """Cancel violation"""
        self.write({'state': 'cancelled'})
    
    def action_view_fine(self):
        """View linked fine record"""
        self.ensure_one()
        if not self.fine_id:
            raise ValidationError('No fine record found!')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Driver Fine',
            'res_model': 'truckguard.driver.fine',
            'res_id': self.fine_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
