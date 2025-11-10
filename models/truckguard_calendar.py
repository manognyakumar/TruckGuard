# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import datetime, date
import calendar


class TruckGuardCalendarMonth(models.TransientModel):
    _name = 'truckguard.calendar.month'
    _description = 'Calendar Month Selection'

    name = fields.Char(string='Month Name', compute='_compute_name', store=True)
    month_num = fields.Integer(string='Month Number', required=True)
    year = fields.Integer(string='Year', default=lambda self: date.today().year)
    attendance_count = fields.Integer(string='Attendance Count', compute='_compute_attendance_count')
    
    @api.depends('month_num')
    def _compute_name(self):
        for record in self:
            if record.month_num:
                record.name = calendar.month_name[record.month_num]
            else:
                record.name = ''
    
    @api.depends('month_num', 'year')
    def _compute_attendance_count(self):
        for record in self:
            if record.month_num and record.year:
                start_date = date(record.year, record.month_num, 1)
                if record.month_num == 12:
                    end_date = date(record.year + 1, 1, 1)
                else:
                    end_date = date(record.year, record.month_num + 1, 1)
                
                record.attendance_count = self.env['truckguard.attendance'].search_count([
                    ('attendance_date', '>=', start_date),
                    ('attendance_date', '<', end_date)
                ])
            else:
                record.attendance_count = 0
    
    @api.model
    def action_populate_months(self):
        """Populate months for current year"""
        current_year = date.today().year
        self.search([]).unlink()  # Clear old records
        
        for month_num in range(1, 13):
            self.create({
                'month_num': month_num,
                'year': current_year,
            })
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Select Month - {current_year}',
            'res_model': 'truckguard.calendar.month',
            'view_mode': 'kanban',
            'target': 'current',
        }
    
    def action_view_days(self):
        """Open day selection for this month"""
        self.ensure_one()
        # Populate days for this month
        day_model = self.env['truckguard.calendar.day']
        day_model.search([]).unlink()
        
        num_days = calendar.monthrange(self.year, self.month_num)[1]
        for day_num in range(1, num_days + 1):
            day_model.create({
                'day': day_num,
                'month': self.month_num,
                'year': self.year,
            })
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'{self.name} {self.year}',
            'res_model': 'truckguard.calendar.day',
            'view_mode': 'kanban',
            'target': 'current',
            'context': {'default_month': self.month_num, 'default_year': self.year}
        }


class TruckGuardCalendarDay(models.TransientModel):
    _name = 'truckguard.calendar.day'
    _description = 'Calendar Day Selection'

    day = fields.Integer(string='Day', required=True)
    month = fields.Integer(string='Month', required=True)
    year = fields.Integer(string='Year', default=lambda self: date.today().year)
    date = fields.Date(string='Date', compute='_compute_date', store=True)
    day_name = fields.Char(string='Day Name', compute='_compute_day_name', store=True)
    is_today = fields.Boolean(string='Is Today', compute='_compute_is_today')
    attendance_count = fields.Integer(string='Total Records', compute='_compute_attendance_stats')
    present_count = fields.Integer(string='Present', compute='_compute_attendance_stats')
    
    @api.depends('day', 'month', 'year')
    def _compute_date(self):
        for record in self:
            if record.day and record.month and record.year:
                record.date = date(record.year, record.month, record.day)
            else:
                record.date = False
    
    @api.depends('date')
    def _compute_day_name(self):
        for record in self:
            if record.date:
                record.day_name = calendar.day_name[record.date.weekday()]
            else:
                record.day_name = ''
    
    @api.depends('date')
    def _compute_is_today(self):
        today = date.today()
        for record in self:
            record.is_today = record.date == today if record.date else False
    
    @api.depends('date')
    def _compute_attendance_stats(self):
        for record in self:
            if record.date:
                attendances = self.env['truckguard.attendance'].search([
                    ('attendance_date', '=', record.date)
                ])
                record.attendance_count = len(attendances)
                record.present_count = len(attendances.filtered(lambda a: a.status == 'present'))
            else:
                record.attendance_count = 0
                record.present_count = 0
    
    def action_view_attendance(self):
        """Open attendance list for this day"""
        self.ensure_one()
        
        # Auto-create attendance records for all drivers scheduled for this day
        self._ensure_attendance_records()
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Attendance - {self.date}',
            'res_model': 'truckguard.attendance',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': [('attendance_date', '=', self.date)],
            'context': {'default_attendance_date': self.date}
        }
    
    def _ensure_attendance_records(self):
        """Create attendance records for all active drivers scheduled for this day"""
        self.ensure_one()
        
        if not self.date:
            return
        
        # Find all drivers with status='active'
        drivers = self.env['truckguard.truckguard'].search([
            ('status', '=', 'active')
        ])
        
        # Get existing attendance records for this date
        existing_attendances = self.env['truckguard.attendance'].search([
            ('attendance_date', '=', self.date)
        ])
        existing_driver_ids = existing_attendances.mapped('driver_id').ids
        
        # Create attendance records for drivers who don't have one yet
        for driver in drivers:
            if driver.id not in existing_driver_ids:
                self.env['truckguard.attendance'].create({
                    'attendance_date': self.date,
                    'driver_id': driver.id,
                    'status': 'scheduled',
                })
