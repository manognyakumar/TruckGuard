# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime, date, timedelta
import calendar


class TruckGuardPerformanceMonth(models.TransientModel):
    """
    Performance Calendar - Month Selection
    
    Transient model for displaying 12 months as a calendar.
    Shows total hours and driver count per month.
    """
    _name = 'truckguard.performance.month'
    _description = 'Performance Calendar Month Selection'

    name = fields.Char(string='Month Name', compute='_compute_name', store=True)
    month_num = fields.Integer(string='Month Number', required=True)
    year = fields.Integer(string='Year', default=lambda self: date.today().year)
    total_hours = fields.Float(string='Total Hours', compute='_compute_stats')
    driver_count = fields.Integer(string='Active Drivers', compute='_compute_stats')
    
    @api.depends('month_num')
    def _compute_name(self):
        """Get month name from number (1=January, 12=December)."""
        for record in self:
            if record.month_num:
                record.name = calendar.month_name[record.month_num]
            else:
                record.name = ''
    
    @api.depends('month_num', 'year')
    def _compute_stats(self):
        """Calculate total hours and driver count for this month."""
        for record in self:
            if record.month_num and record.year:
                # Get month date range
                start_date = date(record.year, record.month_num, 1)
                if record.month_num == 12:
                    end_date = date(record.year + 1, 1, 1)
                else:
                    end_date = date(record.year, record.month_num + 1, 1)
                
                # Get all present attendance records in this month
                attendances = self.env['truckguard.attendance'].search([
                    ('attendance_date', '>=', start_date),
                    ('attendance_date', '<', end_date),
                    ('status', '=', 'present')
                ])
                
                # Calculate totals
                total_hours = sum(attendances.mapped('worked_hours'))
                unique_drivers = set(attendances.mapped('driver_id.id'))
                
                record.total_hours = total_hours
                record.driver_count = len(unique_drivers)
            else:
                record.total_hours = 0.0
                record.driver_count = 0
    
    @api.model
    def action_populate_months(self):
        """Populate all 12 months for the current year."""
        current_year = date.today().year
        self.search([]).unlink()  # Clear old records
        
        for month_num in range(1, 13):
            self.create({
                'month_num': month_num,
                'year': current_year,
            })
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Performance Calendar - {current_year}',
            'res_model': 'truckguard.performance.month',
            'view_mode': 'kanban',
            'target': 'current',
        }
    
    def action_view_weeks(self):
        """Open week selection for the clicked month."""
        self.ensure_one()
        
        # Clear and populate weeks for this month
        week_model = self.env['truckguard.performance.week']
        week_model.search([]).unlink()
        
        # Calculate month date range
        start_date = date(self.year, self.month_num, 1)
        if self.month_num == 12:
            end_date = date(self.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(self.year, self.month_num + 1, 1) - timedelta(days=1)
        
        # Find Monday of first week
        current = start_date
        if current.weekday() != 0:  # If not Monday
            current = current - timedelta(days=current.weekday())
        
        week_num = 1
        while current <= end_date:
            week_end = current + timedelta(days=6)  # Sunday
            week_model.create({
                'week_number': week_num,
                'start_date': current,
                'end_date': week_end,
                'month': self.month_num,
                'year': self.year,
            })
            current = week_end + timedelta(days=1)  # Next Monday
            week_num += 1
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Weeks - {self.name} {self.year}',
            'res_model': 'truckguard.performance.week',
            'view_mode': 'kanban',
            'target': 'current',
            'context': {'default_month': self.month_num, 'default_year': self.year}
        }


class TruckGuardPerformanceWeek(models.TransientModel):
    _name = 'truckguard.performance.week'
    _description = 'Performance Calendar Week Selection'

    week_number = fields.Integer(string='Week Number', required=True)
    start_date = fields.Date(string='Week Start', required=True)
    end_date = fields.Date(string='Week End', required=True)
    month = fields.Integer(string='Month')
    year = fields.Integer(string='Year', default=lambda self: date.today().year)
    total_hours = fields.Float(string='Total Hours', compute='_compute_stats')
    driver_count = fields.Integer(string='Active Drivers', compute='_compute_stats')
    
    @api.depends('start_date', 'end_date')
    def _compute_stats(self):
        for record in self:
            if record.start_date and record.end_date:
                attendances = self.env['truckguard.attendance'].search([
                    ('attendance_date', '>=', record.start_date),
                    ('attendance_date', '<=', record.end_date),
                    ('status', '=', 'present')
                ])
                record.total_hours = sum(attendances.mapped('worked_hours'))
                record.driver_count = len(attendances.mapped('driver_id'))
            else:
                record.total_hours = 0.0
                record.driver_count = 0
    
    def action_view_performance(self):
        """Open performance view for this week"""
        self.ensure_one()
        
        # Create weekly performance records for all active drivers
        self._create_weekly_performance_records()
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Performance - Week {self.week_number} ({self.start_date} to {self.end_date})',
            'res_model': 'truckguard.performance.weekly',
            'view_mode': 'list',
            'target': 'current',
            'domain': [('week_start', '=', self.start_date), ('week_end', '=', self.end_date)],
            'context': {
                'default_week_start': self.start_date,
                'default_week_end': self.end_date,
            }
        }
    
    def _create_weekly_performance_records(self):
        """Create or update weekly performance records for all drivers"""
        self.ensure_one()
        
        # Get all active drivers (using 'status' field, not 'active')
        drivers = self.env['truckguard.truckguard'].search([('status', '=', 'active')])
        
        for driver in drivers:
            # Check if record already exists
            existing = self.env['truckguard.performance.weekly'].search([
                ('driver_id', '=', driver.id),
                ('week_start', '=', self.start_date),
                ('week_end', '=', self.end_date)
            ], limit=1)
            
            if existing:
                # Force recompute by triggering the compute fields
                existing._compute_daily_hours()
                existing._compute_totals()
                existing._compute_csr_rating()
            else:
                # Create new weekly performance record
                self.env['truckguard.performance.weekly'].create({
                    'driver_id': driver.id,
                    'week_start': self.start_date,
                    'week_end': self.end_date,
                })


class TruckGuardPerformanceWeekly(models.Model):
    _name = 'truckguard.performance.weekly'
    _description = 'Weekly Performance Summary'
    _order = 'driver_id, week_start desc'

    driver_id = fields.Many2one('truckguard.truckguard', string='Driver', required=True)
    week_start = fields.Date(string='Week Start', required=True)
    week_end = fields.Date(string='Week End', required=True)
    
    # Daily hours (Monday to Sunday)
    monday_hours = fields.Float(string='Mon', compute='_compute_daily_hours')
    tuesday_hours = fields.Float(string='Tue', compute='_compute_daily_hours')
    wednesday_hours = fields.Float(string='Wed', compute='_compute_daily_hours')
    thursday_hours = fields.Float(string='Thu', compute='_compute_daily_hours')
    friday_hours = fields.Float(string='Fri', compute='_compute_daily_hours')
    saturday_hours = fields.Float(string='Sat', compute='_compute_daily_hours')
    sunday_hours = fields.Float(string='Sun', compute='_compute_daily_hours')
    
    # Weekly totals
    total_hours = fields.Float(string='Total Hours', compute='_compute_totals')
    csr_status = fields.Selection([
        ('underworked', 'Underworked'),
        ('normal', 'Normal'),
        ('overworked', 'Overworked')
    ], string='CSR Status', compute='_compute_csr_rating')
    
    @api.depends('driver_id', 'week_start', 'week_end')
    def _compute_daily_hours(self):
        for record in self:
            if not record.driver_id or not record.week_start or not record.week_end:
                record.monday_hours = 0.0
                record.tuesday_hours = 0.0
                record.wednesday_hours = 0.0
                record.thursday_hours = 0.0
                record.friday_hours = 0.0
                record.saturday_hours = 0.0
                record.sunday_hours = 0.0
                continue
            
            # Get all attendance records for this week
            attendances = self.env['truckguard.attendance'].search([
                ('driver_id', '=', record.driver_id.id),
                ('attendance_date', '>=', record.week_start),
                ('attendance_date', '<=', record.week_end),
            ])
            
            # Map each day to its hours
            current_date = record.week_start
            for day_offset in range(7):
                check_date = current_date + timedelta(days=day_offset)
                day_attendance = attendances.filtered(lambda a: a.attendance_date == check_date)
                hours = sum(day_attendance.mapped('worked_hours'))
                
                day_of_week = check_date.weekday()
                if day_of_week == 0:
                    record.monday_hours = hours
                elif day_of_week == 1:
                    record.tuesday_hours = hours
                elif day_of_week == 2:
                    record.wednesday_hours = hours
                elif day_of_week == 3:
                    record.thursday_hours = hours
                elif day_of_week == 4:
                    record.friday_hours = hours
                elif day_of_week == 5:
                    record.saturday_hours = hours
                elif day_of_week == 6:
                    record.sunday_hours = hours
    
    @api.depends('monday_hours', 'tuesday_hours', 'wednesday_hours', 'thursday_hours', 
                 'friday_hours', 'saturday_hours', 'sunday_hours')
    def _compute_totals(self):
        for record in self:
            record.total_hours = (
                record.monday_hours + record.tuesday_hours + record.wednesday_hours +
                record.thursday_hours + record.friday_hours + record.saturday_hours +
                record.sunday_hours
            )
    
    @api.depends('total_hours')
    def _compute_csr_rating(self):
        """
        Status based on weekly hours:
        Underworked: < 10 hours
        Normal: 10-40 hours
        Overworked: > 40 hours
        """
        for record in self:
            if record.total_hours < 10:
                record.csr_status = 'underworked'
            elif record.total_hours <= 40:
                record.csr_status = 'normal'
            else:
                record.csr_status = 'overworked'
