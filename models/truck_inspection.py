# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class TruckInspection(models.Model):
    _name = 'truckguard.truck.inspection'
    _description = 'Truck Inspection - Weight Checks & Checkpoint Monitoring'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'inspection_datetime desc, id desc'

    name = fields.Char(string='Inspection Reference', required=True, 
                       copy=False, readonly=True, default='New')
    
    # Permit Link - Violations recorded during permit trips
    permit_id = fields.Many2one('transport.permit', string='Transport Permit',
                                tracking=True, ondelete='set null',
                                help='Link to the permit if this inspection occurred during a trip')
    
    # Vehicle and Inspector
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', 
                                 required=True, tracking=True)
    driver_id = fields.Many2one(related='vehicle_id.driver_id', 
                                string='Driver', readonly=True, store=True)
    inspector_user_id = fields.Many2one('res.users', string='Inspector User', 
                                        default=lambda self: self.env.user, 
                                        required=True, tracking=True)
    inspector_id = fields.Many2one('hr.employee', string='Inspector', 
                                   domain=[('is_inspector', '=', True)],
                                   tracking=True,
                                   help='Inspector employee who performed this inspection')
    inspector_name = fields.Char(related='inspector_id.name', string='Inspector Name', readonly=True, store=True)
    inspector_certification = fields.Char(related='inspector_id.inspector_certification', 
                                         string='Inspector Cert #', readonly=True)
    
    # Checkpoint Details
    checkpoint_location = fields.Char(string='Checkpoint Location', 
                                     required=True,
                                     help='Name or description of the inspection location')
    checkpoint_lat = fields.Float(string='Latitude', digits=(10, 6),
                                 help='Latitude coordinate of checkpoint')
    checkpoint_lon = fields.Float(string='Longitude', digits=(10, 6),
                                 help='Longitude coordinate of checkpoint')
    inspection_datetime = fields.Datetime(string='Inspection Date & Time', 
                                         default=fields.Datetime.now, 
                                         required=True, tracking=True)
    
    # Weight Monitoring
    actual_weight_kg = fields.Float(string='Actual Weight (kg)', 
                                   required=True,
                                   help='Actual measured cargo/truck weight',
                                   tracking=True)
    estimated_weight_kg = fields.Float(string='Estimated Weight (kg)',
                                      help='Expected weight from permit/documentation')
    max_capacity = fields.Float(related='vehicle_id.capacity_kg', 
                                string='Max Capacity (kg)', 
                                readonly=True)
    
    weight_variance_kg = fields.Float(string='Weight Variance (kg)', 
                                     compute='_compute_weight_variance', 
                                     store=True)
    weight_variance_percent = fields.Float(string='Weight Variance (%)', 
                                          compute='_compute_weight_variance', 
                                          store=True)
    is_overweight = fields.Boolean(string='Overweight?', 
                                  compute='_compute_weight_variance', 
                                  store=True)
    violation_detected = fields.Boolean(string='Violation Detected', 
                                       compute='_compute_violation_detected', 
                                       store=True,
                                       help='True if weight variance exceeds threshold')
    
    # Violation Details
    violations_ids = fields.One2many('truckguard.violation.record', 'inspection_id',
                                    string='Violation Records',
                                    help='Detailed violation records for this inspection')
    violations_count = fields.Integer(string='Violations Count', 
                                     compute='_compute_violations_count')
    violation_type = fields.Selection([
        ('none', 'No Violation'),
        ('minor', 'Minor Violation'),
        ('major', 'Major Violation'),
        ('overload', 'Overload'),
        ('paperwork', 'Paperwork Missing'),
        ('license', 'License Issue'),
        ('vehicle_condition', 'Vehicle Condition Issue'),
    ], string='Violation Type', default='none', tracking=True)
    
    violation_details = fields.Text(string='Violation Details',
                                   help='Additional notes about violation')
    
    # Fine Management
    fine_amount_aed = fields.Float(string='Fine Amount (AED)', 
                                  compute='_compute_fine_amount', 
                                  store=True,
                                  help='Calculated fine based on violation severity')
    fine_invoice_id = fields.Many2one('account.move', string='Fine Invoice',
                                     readonly=True, copy=False,
                                     help='Auto-created invoice for fine payment')
    fine_status = fields.Selection(related='fine_invoice_id.state', 
                                  string='Fine Payment Status', readonly=True)
    
    # Corrective Actions
    followup_task_id = fields.Many2one('project.task', string='Follow-up Task',
                                      readonly=True, copy=False,
                                      help='Task for corrective action follow-up')
    
    # Driver and Truck Checks
    truck_condition = fields.Selection([
        ('good', 'Good'),
        ('damaged', 'Damaged'),
        ('maintenance_required', 'Requires Maintenance'),
    ], string='Truck Condition', default='good', tracking=True)
    
    paperwork_complete = fields.Boolean(string='Paperwork Complete', 
                                       default=True,
                                       help='Whether all transport paperwork is complete')
    driver_license_valid = fields.Boolean(string='Driver License Valid', 
                                         default=True,
                                         help='Validity of driver\'s license at checkpoint')
    
    # Additional Checks
    tire_condition = fields.Selection([
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
    ], string='Tire Condition', default='good')
    
    brake_condition = fields.Selection([
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
    ], string='Brake Condition', default='good')
    
    lights_functional = fields.Boolean(string='Lights Functional', default=True)
    
    # Weather and Environment
    weather_conditions = fields.Selection([
        ('sunny', 'Sunny'),
        ('cloudy', 'Cloudy'),
        ('rainy', 'Rainy'),
        ('foggy', 'Foggy'),
        ('windy', 'Windy'),
        ('stormy', 'Stormy'),
    ], string='Weather Conditions', default='sunny')
    
    # Additional Info
    photos = fields.Binary(string='Photo Evidence',
                          help='Photo attachments as evidence')
    photos_filename = fields.Char(string='Photo Filename')
    
    notes = fields.Text(string='Inspector Remarks')
    signature = fields.Binary(string='Inspector Signature')
    
    # Inspection Results
    inspection_result = fields.Selection([
        ('pass', 'Pass'),
        ('warning', 'Warning'),
        ('fail', 'Fail'),
    ], string='Inspection Result', required=True, default='pass', 
       compute='_compute_inspection_result', store=True, tracking=True)
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('completed', 'Completed'),
        ('approved', 'Approved'),
        ('closed', 'Closed'),
    ], string='Status', default='draft', required=True, tracking=True)
    
    active = fields.Boolean(string='Active', default=True)
    
    company_id = fields.Many2one('res.company', string='Company', 
                                  default=lambda self: self.env.company)
    
    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('truckguard.truck.inspection') or 'New'
        return super(TruckInspection, self).create(vals)
    
    @api.depends('violations_ids')
    def _compute_violations_count(self):
        """Count number of violation records"""
        for record in self:
            record.violations_count = len(record.violations_ids)
    
    @api.depends('actual_weight_kg', 'estimated_weight_kg', 'max_capacity')
    def _compute_weight_variance(self):
        for record in self:
            if record.estimated_weight_kg:
                record.weight_variance_kg = record.actual_weight_kg - record.estimated_weight_kg
                if record.estimated_weight_kg > 0:
                    record.weight_variance_percent = (record.weight_variance_kg / record.estimated_weight_kg) * 100
                else:
                    record.weight_variance_percent = 0.0
            else:
                record.weight_variance_kg = 0.0
                record.weight_variance_percent = 0.0
            
            # Check if overweight
            if record.max_capacity > 0:
                record.is_overweight = record.actual_weight_kg > record.max_capacity
            else:
                record.is_overweight = False
    
    @api.depends('weight_variance_percent', 'is_overweight', 'paperwork_complete', 
                 'driver_license_valid', 'truck_condition')
    def _compute_violation_detected(self):
        """
        Detect violations based on:
        - Weight variance > 10%
        - Overweight condition
        - Missing paperwork
        - Invalid driver license
        - Poor truck condition
        """
        for record in self:
            violation = False
            
            # Weight variance threshold: 10%
            if abs(record.weight_variance_percent) > 10:
                violation = True
            
            if record.is_overweight:
                violation = True
            
            if not record.paperwork_complete:
                violation = True
            
            if not record.driver_license_valid:
                violation = True
            
            if record.truck_condition in ['damaged', 'maintenance_required']:
                violation = True
            
            record.violation_detected = violation
    
    @api.depends('violation_type', 'weight_variance_percent', 'is_overweight')
    def _compute_fine_amount(self):
        """
        Calculate fine based on violation type and severity.
        Fine structure (AED):
        - Minor violation: 500 AED
        - Major violation: 2000 AED
        - Overload: 3000 AED + 100 AED per excess ton
        - Paperwork missing: 1000 AED
        - License issue: 1500 AED
        - Vehicle condition: 1000 AED
        """
        for record in self:
            fine = 0.0
            
            if record.violation_type == 'minor':
                fine = 500.0
            elif record.violation_type == 'major':
                fine = 2000.0
            elif record.violation_type == 'overload':
                fine = 3000.0
                if record.max_capacity > 0 and record.actual_weight_kg > record.max_capacity:
                    excess_kg = record.actual_weight_kg - record.max_capacity
                    excess_tons = excess_kg / 1000.0
                    fine += excess_tons * 100.0  # 100 AED per excess ton
            elif record.violation_type == 'paperwork':
                fine = 1000.0
            elif record.violation_type == 'license':
                fine = 1500.0
            elif record.violation_type == 'vehicle_condition':
                fine = 1000.0
            
            record.fine_amount_aed = fine
    
    @api.depends('violation_detected', 'violation_type', 'paperwork_complete', 
                 'driver_license_valid', 'truck_condition')
    def _compute_inspection_result(self):
        for record in self:
            if record.violation_type in ['major', 'overload'] or \
               record.truck_condition == 'damaged' or \
               not record.driver_license_valid:
                record.inspection_result = 'fail'
            elif record.violation_detected or \
                 record.violation_type == 'minor' or \
                 not record.paperwork_complete:
                record.inspection_result = 'warning'
            else:
                record.inspection_result = 'pass'
    
    @api.constrains('actual_weight_kg')
    def _check_weight(self):
        for record in self:
            if record.actual_weight_kg < 0:
                raise ValidationError('Actual weight cannot be negative!')
    
    @api.constrains('checkpoint_lat', 'checkpoint_lon')
    def _check_coordinates(self):
        for record in self:
            if record.checkpoint_lat and (record.checkpoint_lat < -90 or record.checkpoint_lat > 90):
                raise ValidationError('Latitude must be between -90 and 90 degrees!')
            if record.checkpoint_lon and (record.checkpoint_lon < -180 or record.checkpoint_lon > 180):
                raise ValidationError('Longitude must be between -180 and 180 degrees!')
    
    def action_complete(self):
        """Mark inspection as completed"""
        self.write({'state': 'completed'})
        # Auto-generate fine invoice if violation detected
        for record in self:
            if record.fine_amount_aed > 0 and not record.fine_invoice_id:
                record._create_fine_invoice()
    
    def action_approve(self):
        """Approve the inspection"""
        self.write({'state': 'approved'})
    
    def action_close(self):
        """Close the inspection"""
        self.write({'state': 'closed'})
    
    def action_reset_to_draft(self):
        """Reset to draft"""
        self.write({'state': 'draft'})
    
    def action_create_followup_task(self):
        """Create a follow-up task for corrective actions"""
        self.ensure_one()
        if not self.followup_task_id:
            task_vals = {
                'name': f'Follow-up: {self.name} - {self.checkpoint_location}',
                'description': f"""
                    Inspection: {self.name}
                    Vehicle: {self.vehicle_id.name}
                    Violation Type: {dict(self._fields['violation_type'].selection).get(self.violation_type)}
                    Violation Details: {self.violation_details or 'N/A'}
                    Fine Amount: {self.fine_amount_aed} AED
                """,
                'user_id': self.inspector_user_id.id,
            }
            task = self.env['project.task'].create(task_vals)
            self.followup_task_id = task.id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Follow-up Task',
            'res_model': 'project.task',
            'res_id': self.followup_task_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    def action_view_followup_task(self):
        """View the follow-up task"""
        self.ensure_one()
        if not self.followup_task_id:
            return self.action_create_followup_task()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Follow-up Task',
            'res_model': 'project.task',
            'res_id': self.followup_task_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    def action_view_fine_invoice(self):
        """View the fine invoice"""
        self.ensure_one()
        if not self.fine_invoice_id:
            raise ValidationError('No fine invoice found!')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Fine Invoice',
            'res_model': 'account.move',
            'res_id': self.fine_invoice_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    def action_view_violations(self):
        """View violation records for this inspection"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Violation Records',
            'res_model': 'truckguard.violation.record',
            'domain': [('inspection_id', '=', self.id)],
            'view_mode': 'tree,form',
            'target': 'current',
            'context': {'default_inspection_id': self.id},
        }
    
    def action_add_violation(self):
        """Add a new violation record"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Add Violation',
            'res_model': 'truckguard.violation.record',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_inspection_id': self.id,
                'default_inspector_id': self.inspector_id.id if self.inspector_id else False,
            },
        }
    
    def _create_fine_invoice(self):
        """Create invoice for fine payment"""
        self.ensure_one()
        
        # Get default product for fines (you may need to create this product)
        fine_product = self.env.ref('truckguard.product_inspection_fine', raise_if_not_found=False)
        
        if not fine_product:
            # Create fine product if it doesn't exist
            fine_product = self.env['product.product'].create({
                'name': 'Inspection Fine',
                'type': 'service',
                'list_price': 0.0,
                'invoice_policy': 'order',
            })
        
        # Get partner from vehicle or driver
        partner = self.vehicle_id.driver_id.partner_id if self.vehicle_id.driver_id else False
        
        if not partner:
            raise ValidationError('Cannot create fine invoice: No partner found for vehicle driver!')
        
        invoice_vals = {
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [(0, 0, {
                'product_id': fine_product.id,
                'name': f'Inspection Fine - {self.name} ({dict(self._fields["violation_type"].selection).get(self.violation_type)})',
                'quantity': 1,
                'price_unit': self.fine_amount_aed,
            })],
        }
        
        invoice = self.env['account.move'].create(invoice_vals)
        self.fine_invoice_id = invoice.id
        
        return invoice

