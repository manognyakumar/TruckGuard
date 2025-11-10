# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime


class TruckGuardAttendance(models.Model):
    """
    Daily Attendance Tracking for Drivers
    
    Records check-in/check-out times and calculates worked hours.
    Auto-syncs with Performance calendar for weekly tracking.
    """
    _name = 'truckguard.attendance'
    _description = 'TruckGuard Daily Attendance'
    _order = 'attendance_date desc'

    # === Basic Fields ===
    name = fields.Char(string='Name', compute='_compute_name', store=True)
    attendance_date = fields.Date(
        string='Date', 
        required=True, 
        default=fields.Date.today
    )
    driver_id = fields.Many2one(
        'truckguard.truckguard', 
        string='Driver', 
        required=True
    )
    employee_id = fields.Many2one(
        'hr.employee', 
        string='Employee', 
        related='driver_id.employee_id', 
        store=True
    )
    status = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('on_leave', 'On Leave'),
    ], string='Status', default='scheduled', required=True)
    
    # === Time Tracking ===
    check_in = fields.Datetime(string='Check In')
    check_out = fields.Datetime(string='Check Out')
    worked_hours = fields.Float(
        string='Worked Hours', 
        compute='_compute_worked_hours', 
        store=True
    )
    notes = fields.Text(string='Notes')
    
    # === Constraints ===
    _sql_constraints = [
        ('unique_driver_date', 
         'unique(driver_id, attendance_date)', 
         'A driver can only have one attendance record per day!')
    ]
    
    # === Computed Fields ===
    
    @api.depends('attendance_date', 'driver_id')
    def _compute_name(self):
        """Generate display name from driver and date."""
        for record in self:
            if record.driver_id and record.attendance_date:
                record.name = f"{record.driver_id.name} - {record.attendance_date}"
            else:
                record.name = "New Attendance"
    
    @api.depends('check_in', 'check_out')
    def _compute_worked_hours(self):
        """Calculate worked hours from check-in to check-out."""
        for record in self:
            if record.check_in and record.check_out:
                delta = record.check_out - record.check_in
                record.worked_hours = delta.total_seconds() / 3600.0
            else:
                record.worked_hours = 0.0
    
    # === Onchange Methods ===
    
    @api.onchange('check_in', 'check_out')
    def _onchange_check_times(self):
        """
        Auto-update status based on check-in and check-out:
        - If both check-in and check-out exist: Present
        - If only check-in or neither exist: Absent
        """
        for record in self:
            if record.check_in and record.check_out:
                record.status = 'present'
            else:
                record.status = 'absent'
    
    @api.onchange('attendance_date', 'check_in')
    def _onchange_adjust_check_in_date(self):
        """
        Auto-adjust check-in date to match attendance_date.
        Keeps the time but ensures the date is correct.
        """
        for record in self:
            if record.check_in and record.attendance_date:
                check_in_time = record.check_in.time()
                new_check_in = datetime.combine(record.attendance_date, check_in_time)
                record.check_in = new_check_in
    
    @api.onchange('attendance_date', 'check_out')
    def _onchange_adjust_check_out_date(self):
        """
        Auto-adjust check-out date to match attendance_date.
        Keeps the time but ensures the date is correct.
        """
        for record in self:
            if record.check_out and record.attendance_date:
                check_out_time = record.check_out.time()
                new_check_out = datetime.combine(record.attendance_date, check_out_time)
                record.check_out = new_check_out
    
    # === CRUD Methods ===
    
    def write(self, vals):
        """
        Update status automatically when check-in or check-out changes.
        """
        result = super(TruckGuardAttendance, self).write(vals)
        
        # Auto-update status based on check-in and check-out
        if 'check_in' in vals or 'check_out' in vals:
            for record in self:
                if record.check_in and record.check_out:
                    if record.status != 'present':
                        super(TruckGuardAttendance, record).write({'status': 'present'})
                else:
                    if record.status != 'absent':
                        super(TruckGuardAttendance, record).write({'status': 'absent'})
        
        return result
    
    @api.model_create_multi
    def create(self, vals_list):
        """
        Set initial status based on check-in and check-out when creating.
        """
        records = super(TruckGuardAttendance, self).create(vals_list)
        
        for record in records:
            if record.check_in and record.check_out:
                if record.status != 'present':
                    super(TruckGuardAttendance, record).write({'status': 'present'})
            elif not record.check_in and not record.check_out:
                if record.status not in ['absent', 'scheduled']:
                    super(TruckGuardAttendance, record).write({'status': 'absent'})
        
        return records
    
    # === Action Methods ===
    
    def action_mark_present(self):
        """Mark driver as present and record check-in time"""
        for record in self:
            record.write({
                'status': 'present',
                'check_in': fields.Datetime.now() if not record.check_in else record.check_in
            })
        return True
    
    def action_mark_absent(self):
        """Mark driver as absent"""
        self.write({'status': 'absent'})
        return True
    
    def action_mark_late(self):
        """Mark driver as late"""
        for record in self:
            record.write({
                'status': 'late',
                'check_in': fields.Datetime.now() if not record.check_in else record.check_in
            })
        return True
    
    def action_check_out(self):
        """Record check-out time"""
        self.write({'check_out': fields.Datetime.now()})
        return True


class TruckGuardAttendanceWizard(models.TransientModel):
    _name = 'truckguard.attendance.wizard'
    _description = 'Daily Attendance Wizard'

    attendance_date = fields.Date(string='Date', required=True, default=fields.Date.today)
    attendance_line_ids = fields.One2many('truckguard.attendance.wizard.line', 'wizard_id', string='Attendance Lines')
    driver_search = fields.Char(string='Search Driver')
    
    @api.onchange('attendance_date', 'driver_search')
    def _onchange_attendance_date(self):
        """Refresh driver list when date or search changes"""
        if self.attendance_date:
            # Get day of week
            date_obj = fields.Date.from_string(self.attendance_date)
            day_name = date_obj.strftime('%A').lower()
            
            # Build domain for drivers
            domain = [
                (day_name, '=', True),
                ('status', '=', 'active')
            ]
            
            # Add search filter if provided
            if self.driver_search:
                domain.append(('name', 'ilike', self.driver_search))
            
            # Find all drivers scheduled for this day
            drivers = self.env['truckguard.truckguard'].search(domain)
            
            # Create attendance lines
            lines = []
            for driver in drivers:
                # Check if attendance record already exists
                existing = self.env['truckguard.attendance'].search([
                    ('driver_id', '=', driver.id),
                    ('attendance_date', '=', self.attendance_date)
                ], limit=1)
                
                lines.append((0, 0, {
                    'driver_id': driver.id,
                    'attendance_id': existing.id if existing else False,
                    'is_present': existing.status == 'present' if existing else False,
                }))
            
            # Update the lines
            self.attendance_line_ids = [(5, 0, 0)] + lines
    
    @api.model
    def default_get(self, fields_list):
        res = super(TruckGuardAttendanceWizard, self).default_get(fields_list)
        
        # Get selected date from context or use today
        attendance_date = self.env.context.get('default_attendance_date', fields.Date.today())
        res['attendance_date'] = attendance_date
        
        # Get day of week (0=Monday, 6=Sunday)
        date_obj = fields.Date.from_string(attendance_date)
        day_name = date_obj.strftime('%A').lower()
        
        # Find all drivers scheduled for this day
        drivers = self.env['truckguard.truckguard'].search([
            (day_name, '=', True),
            ('status', '=', 'active')
        ])
        
        # Create attendance lines
        lines = []
        for driver in drivers:
            # Check if attendance record already exists
            existing = self.env['truckguard.attendance'].search([
                ('driver_id', '=', driver.id),
                ('attendance_date', '=', attendance_date)
            ], limit=1)
            
            lines.append((0, 0, {
                'driver_id': driver.id,
                'attendance_id': existing.id if existing else False,
                'is_present': existing.status == 'present' if existing else False,
            }))
        
        res['attendance_line_ids'] = lines
        return res
    
    def action_save_attendance(self):
        """Close the wizard - attendance is already saved via onchange"""
        return {'type': 'ir.actions.act_window_close'}


class TruckGuardAttendanceWizardLine(models.TransientModel):
    _name = 'truckguard.attendance.wizard.line'
    _description = 'Daily Attendance Wizard Line'

    wizard_id = fields.Many2one('truckguard.attendance.wizard', string='Wizard', required=True, ondelete='cascade')
    driver_id = fields.Many2one('truckguard.truckguard', string='Driver', required=True)
    driver_name = fields.Char(string='Driver', related='driver_id.name', readonly=True)
    attendance_id = fields.Many2one('truckguard.attendance', string='Attendance Record')
    is_present = fields.Boolean(string='Present', default=False)
    
    @api.onchange('is_present')
    def _onchange_is_present(self):
        """Immediately save attendance when toggled"""
        if self.driver_id and self.wizard_id.attendance_date:
            if self.is_present:
                # Mark as present - create or update attendance
                if self.attendance_id:
                    self.attendance_id.write({
                        'status': 'present',
                        'check_in': fields.Datetime.now()
                    })
                else:
                    # Create new attendance record
                    attendance = self.env['truckguard.attendance'].create({
                        'driver_id': self.driver_id.id,
                        'attendance_date': self.wizard_id.attendance_date,
                        'status': 'present',
                        'check_in': fields.Datetime.now()
                    })
                    self.attendance_id = attendance.id
            else:
                # Mark as absent or remove
                if self.attendance_id:
                    self.attendance_id.write({'status': 'scheduled'})
