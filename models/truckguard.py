# -*- coding: utf-8 -*-

from odoo import models, fields, api


class TruckGuard(models.Model):
    _name = 'truckguard.truckguard'
    _description = 'TruckGuard Driver'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Driver Name', required=True, tracking=True)
    email = fields.Char(string='Email', required=True, tracking=True)
    phone = fields.Char(string='Phone')
    license_number = fields.Char(string='License Number')
    truck_number = fields.Char(string='Truck Number')
    status = fields.Selection([
        ('active', 'Active'),
        ('on_leave', 'On Leave'),
        ('inactive', 'Inactive'),
    ], string='Status', default='active', required=True, tracking=True)
    notes = fields.Text(string='Notes')
    
    # HR Integration
    employee_id = fields.Many2one('hr.employee', string='Related Employee', tracking=True)
    department_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id', store=True, readonly=True)
    job_id = fields.Many2one('hr.job', string='Job Position', related='employee_id.job_id', store=True, readonly=True)
    work_email = fields.Char(string='Work Email', related='employee_id.work_email', readonly=True)
    work_phone = fields.Char(string='Work Phone', related='employee_id.work_phone', readonly=True)
    
    @api.model_create_multi
    def create(self, vals_list):
        """Auto-create employee record when driver is created"""
        drivers = super(TruckGuard, self).create(vals_list)
        
        # Get or create Drivers department
        drivers_dept = self.env['hr.department'].search([('name', '=', 'Drivers')], limit=1)
        if not drivers_dept:
            drivers_dept = self.env['hr.department'].create({'name': 'Drivers'})
        
        for driver in drivers:
            if not driver.employee_id:
                # Create corresponding employee record
                employee_vals = {
                    'name': driver.name,
                    'work_email': driver.email,
                    'work_phone': driver.phone,
                    'department_id': drivers_dept.id,
                }
                employee = self.env['hr.employee'].create(employee_vals)
                driver.employee_id = employee.id
                # Link employee back to driver
                employee.driver_id = driver.id
        
        return drivers
    
    def write(self, vals):
        """Update employee record when driver is updated"""
        result = super(TruckGuard, self).write(vals)
        
        for driver in self:
            if driver.employee_id:
                # Sync changes to employee
                employee_vals = {}
                if 'name' in vals:
                    employee_vals['name'] = driver.name
                if 'email' in vals:
                    employee_vals['work_email'] = driver.email
                if 'phone' in vals:
                    employee_vals['work_phone'] = driver.phone
                
                if employee_vals:
                    driver.employee_id.write(employee_vals)
        
        return result
    
    def action_send_email(self):
        """Send email to this driver"""
        template = self.env.ref('truckguard.email_template_truckguard_v2')
        for record in self:
            if record.email:
                template.send_mail(record.id, force_send=True)
        return True
    
    def action_send_bulk_email(self):
        """Send emails to multiple selected drivers"""
        template = self.env.ref('truckguard.email_template_truckguard_v2')
        for record in self:
            if record.email:
                template.send_mail(record.id, force_send=True)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Emails Sent',
                'message': f'{len(self)} email(s) sent successfully!',
                'type': 'success',
                'sticky': False,
            }
        }
    
    def action_view_employee(self):
        """Open related employee record"""
        self.ensure_one()
        if not self.employee_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'No Employee Linked',
                    'message': 'Please link an employee first.',
                    'type': 'warning',
                    'sticky': False,
                }
            }
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.employee',
            'res_id': self.employee_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
