# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ViolationReportWizard(models.TransientModel):
    _name = 'truckguard.violation.report.wizard'
    _description = 'Violations Summary Report Wizard'

    date_from = fields.Date(string='From Date', required=True, 
                           default=lambda self: fields.Date.context_today(self).replace(day=1))
    date_to = fields.Date(string='To Date', required=True, 
                         default=fields.Date.context_today)
    driver_id = fields.Many2one('hr.employee', string='Driver')
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle')
    
    # Computed fields for report
    total_violations = fields.Integer(string='Total Violations', compute='_compute_report_data')
    violation_ids = fields.Many2many('truckguard.violation', string='Violations', compute='_compute_report_data')
    category_stats = fields.Text(string='Category Statistics', compute='_compute_report_data')

    @api.depends('date_from', 'date_to', 'driver_id', 'vehicle_id')
    def _compute_report_data(self):
        for wizard in self:
            domain = [
                ('date', '>=', wizard.date_from),
                ('date', '<=', wizard.date_to)
            ]
            if wizard.driver_id:
                domain.append(('driver_id', '=', wizard.driver_id.id))
            if wizard.vehicle_id:
                domain.append(('vehicle_id', '=', wizard.vehicle_id.id))
            
            violations = self.env['truckguard.violation'].search(domain)
            wizard.violation_ids = violations
            wizard.total_violations = len(violations)
            
            # Calculate statistics by category
            if violations:
                stats = []
                for category_key, category_label in self.env['truckguard.violation']._fields['category'].selection:
                    count = len(violations.filtered(lambda v: v.category == category_key))
                    percentage = (count / len(violations) * 100) if violations else 0
                    stats.append({
                        'category': category_label,
                        'count': count,
                        'percentage': percentage
                    })
                wizard.category_stats = str(stats)
            else:
                wizard.category_stats = '[]'
    
    def get_category_stats(self):
        """Helper method to get category stats as list for template"""
        self.ensure_one()
        import ast
        return ast.literal_eval(self.category_stats) if self.category_stats else []

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_from > record.date_to:
                raise UserError(_('Start date must be before end date'))

    def action_generate_report(self):
        self.ensure_one()

        return self.env.ref('truckguard.action_report_violations').report_action(self)
