# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrEmployee(models.Model):
    _inherit = 'hr.employee'
    
    driver_id = fields.Many2one('truckguard.truckguard', string='Driver Record', readonly=True)
    is_driver = fields.Boolean(string='Is Driver', compute='_compute_is_driver', store=True)
    violations_count = fields.Integer(string='Violations Count', default=0, 
                                      help='Number of traffic/compliance violations')
    
    # Inspector fields
    is_inspector = fields.Boolean(string='Is Inspector', default=False,
                                   help='Check if this employee is a compliance inspector')
    inspector_id = fields.Char(string='Inspector ID', help='Unique inspector identification number')
    inspector_certification = fields.Char(string='Inspector Certification',
                                          help='Certification number or license')
    inspector_specialization = fields.Selection([
        ('weight', 'Weight & Load Inspection'),
        ('vehicle', 'Vehicle Condition Inspection'),
        ('compliance', 'General Compliance Inspection'),
        ('safety', 'Safety & Equipment Inspection'),
    ], string='Specialization', help='Inspector area of expertise')
    active_inspector = fields.Boolean(string='Active Inspector', default=True,
                                      help='Inspector is currently active for assignments')
    inspection_count = fields.Integer(string='Inspections Count', compute='_compute_inspection_count')
    violation_found_count = fields.Integer(string='Violations Found', compute='_compute_inspection_count')
    
    @api.depends('is_inspector')
    def _compute_inspection_count(self):
        """Compute number of inspections performed by this inspector"""
        for employee in self:
            if employee.is_inspector:
                inspections = self.env['truckguard.truck.inspection'].search_count([
                    ('inspector_id', '=', employee.id)
                ])
                violations = self.env['truckguard.truck.inspection'].search_count([
                    ('inspector_id', '=', employee.id),
                    ('violations_ids', '!=', False)
                ])
                employee.inspection_count = inspections
                employee.violation_found_count = violations
            else:
                employee.inspection_count = 0
                employee.violation_found_count = 0
    
    @api.depends('department_id', 'department_id.name')
    def _compute_is_driver(self):
        """Check if employee is in Drivers department"""
        for employee in self:
            employee.is_driver = employee.department_id and 'driver' in employee.department_id.name.lower()
    
    @api.model_create_multi
    def create(self, vals_list):
        """Auto-create driver record when employee is created in Drivers department"""
        employees = super(HrEmployee, self).create(vals_list)
        
        for employee in employees:
            if employee.is_driver and not employee.driver_id:
                # Create corresponding driver record
                driver_vals = {
                    'name': employee.name,
                    'email': employee.work_email or employee.private_email or '',
                    'phone': employee.work_phone or employee.mobile_phone or '',
                    'employee_id': employee.id,
                    'status': 'active',
                }
                driver = self.env['truckguard.truckguard'].create(driver_vals)
                employee.driver_id = driver.id
                
        return employees
    
    def write(self, vals):
        """Update driver record when employee is updated"""
        result = super(HrEmployee, self).write(vals)
        
        for employee in self:
            # Check if employee is in Drivers department (direct check, not relying on computed field)
            is_in_drivers_dept = employee.department_id and 'driver' in employee.department_id.name.lower()
            
            # If employee is in Drivers department and doesn't have driver record, create one
            if is_in_drivers_dept and not employee.driver_id:
                driver_vals = {
                    'name': employee.name,
                    'email': employee.work_email or employee.private_email or '',
                    'phone': employee.work_phone or employee.mobile_phone or '',
                    'employee_id': employee.id,
                    'status': 'active',
                }
                driver = self.env['truckguard.truckguard'].create(driver_vals)
                employee.driver_id = driver.id
            
            # If employee has driver record, sync the data
            elif employee.driver_id:
                driver_vals = {}
                if 'name' in vals:
                    driver_vals['name'] = employee.name
                if 'work_email' in vals or 'private_email' in vals:
                    driver_vals['email'] = employee.work_email or employee.private_email or employee.driver_id.email
                if 'work_phone' in vals or 'mobile_phone' in vals:
                    driver_vals['phone'] = employee.work_phone or employee.mobile_phone or employee.driver_id.phone
                
                if driver_vals:
                    employee.driver_id.write(driver_vals)
        
        return result
    
    def action_view_driver(self):
        """Open related driver record"""
        self.ensure_one()
        if not self.driver_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'No Driver Record',
                    'message': 'This employee is not linked to a driver.',
                    'type': 'warning',
                    'sticky': False,
                }
            }
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'truckguard.truckguard',
            'res_id': self.driver_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    @api.model
    def sync_drivers_from_employees(self):
        """
        Scheduled action to sync all employees in Drivers department to TruckGuard.
        This ensures any employees created through imports, API, or other methods
        are automatically synced to driver records.
        """
        # Find all employees in Drivers department without driver records
        employees_without_drivers = self.search([
            ('is_driver', '=', True),
            ('driver_id', '=', False)
        ])
        
        created_count = 0
        for employee in employees_without_drivers:
            driver_vals = {
                'name': employee.name,
                'email': employee.work_email or employee.private_email or '',
                'phone': employee.work_phone or employee.mobile_phone or '',
                'employee_id': employee.id,
                'status': 'active',
            }
            
            try:
                driver = self.env['truckguard.truckguard'].create(driver_vals)
                employee.driver_id = driver.id
                created_count += 1
            except Exception as e:
                # Log error but continue processing other employees
                self.env['ir.logging'].create({
                    'name': 'TruckGuard Sync',
                    'type': 'server',
                    'level': 'error',
                    'message': f'Failed to create driver for employee {employee.name}: {str(e)}',
                    'path': 'truckguard.models.hr_employee',
                    'func': 'sync_drivers_from_employees',
                })
        
        if created_count > 0:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Drivers Synced',
                    'message': f'{created_count} driver record(s) created successfully!',
                    'type': 'success',
                    'sticky': False,
                }
            }
        
        return True
