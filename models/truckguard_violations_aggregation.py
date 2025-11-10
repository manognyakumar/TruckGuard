# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime, timedelta
import json

class ViolationsAggregation(models.Model):
    """
    Violations Table 2: Driver Aggregation for Permit Risk Scoring
    
    Purpose:
    - Aggregate violation points per driver over time window
    - Provide risk score for permit predictor function
    - Support driver performance dashboard
    - Enable behavioral feedback workflows
    
    Integration Points:
    - Called by: permit.py → predictor() function
    - Reads from: truckguard.violation (Table 1)
    - Used by: HR dashboard, permit approval workflow
    """
    
    _name = 'truckguard.violations.aggregation'
    _description = 'Driver Violation Points Aggregation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'driver_id'
    _order = 'violation_score desc'
    
    # Primary Fields
    driver_id = fields.Many2one(
        'hr.employee',
        string='Driver',
        required=True,
        index=True,
        ondelete='cascade',
        help='Driver linked to aggregated violation records',
        unique=True,
    )
    
    # Aggregation Windows
    aggregation_period_days = fields.Integer(
        string='Aggregation Period (Days)',
        default=180,
        help='Number of days to look back for violations'
    )
    
    last_updated = fields.Datetime(
        string='Last Updated',
        default=fields.Datetime.now,
        help='When aggregation was last recalculated'
    )
    
    # Scoring Fields
    violation_score = fields.Integer(
        string='Cumulative Violation Score',
        compute='_compute_violation_score',
        store=True,
        help='Total points aggregated over the period'
    )
    
    risk_level = fields.Selection([
        ('low', 'Low Risk (0-10 points)'),
        ('medium', 'Medium Risk (11-25 points)'),
        ('high', 'High Risk (26-50 points)'),
        ('critical', 'Critical Risk (50+ points)'),
    ], string='Risk Level', compute='_compute_risk_level', store=True)
    
    # Violation Breakdown
    violation_count = fields.Integer(
        string='Total Violations',
        compute='_compute_violation_stats',
        store=True
    )
    
    violation_details = fields.Json(
        string='Violation Breakdown',
        compute='_compute_violation_stats',
        store=True,
        help='JSON: {category: count, driver_fines: 2, vehicle_co2: 1, ...}'
    )
    
    # Related Records
    violation_ids = fields.One2many(
        'truckguard.violation',
        'driver_aggregation_id',
        string='Related Violations',
        readonly=True
    )
    
    # Status
    active = fields.Boolean(string='Active', default=True)
    notes = fields.Text(string='Notes', help='Coaching notes, warnings, etc.')
    
    # ============ POINT SCORING CONFIGURATION ============
    # Severity multipliers per violation category
    VIOLATION_POINT_WEIGHTS = {
        'driver_fines': 5,              # Speeding, traffic violations
        'driver_accidents': 15,          # Traffic/parking accidents
        'driver_weight': 10,             # Weight regulation violations
        'driver_other': 3,               # Other driver violations
        'vehicle_co2': 4,                # Emissions violations
        'vehicle_servicing': 8,          # Maintenance/inspection failures
    }
    
    @api.depends('driver_id', 'aggregation_period_days')
    def _compute_violation_score(self):
        """
        Calculate cumulative violation points for driver over time window
        
        Logic:
        1. Query all violations for driver in past N days
        2. Multiply count by severity weight per category
        3. Sum across all categories
        4. Store for permit predictor use
        """
        for record in self:
            if not record.driver_id:
                record.violation_score = 0
                continue
            
            cutoff_date = datetime.now() - timedelta(days=record.aggregation_period_days)
            
            # Find all violations for this driver in the window
            violations = self.env['truckguard.violation'].search([
                ('driver_id', '=', record.driver_id.id),
                ('date', '>=', cutoff_date.strftime('%Y-%m-%d')),
                ('state', '!=', 'cancelled'),  # Exclude cancelled violations
            ])
            
            # Calculate weighted score
            total_score = 0
            for violation in violations:
                weight = self.VIOLATION_POINT_WEIGHTS.get(violation.category, 1)
                total_score += weight
            
            record.violation_score = total_score
    
    @api.depends('violation_score')
    def _compute_risk_level(self):
        """Categorize risk based on score"""
        for record in self:
            score = record.violation_score
            if score >= 50:
                record.risk_level = 'critical'
            elif score >= 26:
                record.risk_level = 'high'
            elif score >= 11:
                record.risk_level = 'medium'
            else:
                record.risk_level = 'low'
    
    @api.depends('driver_id', 'aggregation_period_days')
    def _compute_violation_stats(self):
        """
        Build violation breakdown by category
        
        Returns:
        {
            'total': 6,
            'driver_fines': 2,
            'driver_accidents': 1,
            'vehicle_co2': 3,
            ...
        }
        """
        for record in self:
            if not record.driver_id:
                record.violation_count = 0
                record.violation_details = {}
                continue
            
            cutoff_date = datetime.now() - timedelta(days=record.aggregation_period_days)
            
            violations = self.env['truckguard.violation'].search([
                ('driver_id', '=', record.driver_id.id),
                ('date', '>=', cutoff_date.strftime('%Y-%m-%d')),
                ('state', '!=', 'cancelled'),
            ])
            
            record.violation_count = len(violations)
            
            # Build category breakdown
            breakdown = {}
            for violation in violations:
                category = violation.category
                breakdown[category] = breakdown.get(category, 0) + 1
            
            record.violation_details = breakdown
    
    @api.model
    def refresh_all_aggregations(self):
        """
        Refresh all driver aggregations - call this daily via cron
        
        Purpose: Keep violation scores current for permit predictor
        """
        all_drivers = self.env['hr.employee'].search([('active', '=', True)])
        
        for driver in all_drivers:
            agg = self.search([('driver_id', '=', driver.id)], limit=1)
            if not agg:
                agg = self.create({'driver_id': driver.id})
            
            # Force recompute
            agg.last_updated = datetime.now()
            agg._compute_violation_score()
            agg._compute_risk_level()
            agg._compute_violation_stats()
    
    def get_risk_score_for_permit(self):
        """
        Get risk score for permit predictor function
        
        Used by: permit.py → predict_permit_approval()
        Returns: {
            'driver_id': 1,
            'score': 35,
            'risk_level': 'high',
            'violation_count': 6,
            'details': {...}
        }
        """
        return {
            'driver_id': self.driver_id.id,
            'score': self.violation_score,
            'risk_level': self.risk_level,
            'violation_count': self.violation_count,
            'details': self.violation_details,
            'last_updated': self.last_updated,
        }
    
    def get_driver_performance_summary(self):
        """
        Build driver performance dashboard data
        
        Used by: HR dashboards, permit approval workflows
        Returns formatted summary with coaching recommendations
        """
        summary = {
            'driver_name': self.driver_id.name,
            'risk_score': self.violation_score,
            'risk_level': self.risk_level,
            'violations_6m': self.violation_count,
            'categories': self.violation_details,
            'status': 'needs_coaching' if self.risk_level in ['high', 'critical'] else 'compliant',
        }
        
        # Add coaching recommendations
        if self.risk_level == 'critical':
            summary['recommendation'] = 'Immediate suspension recommended until retraining'
        elif self.risk_level == 'high':
            summary['recommendation'] = 'Mandatory retraining and closer monitoring required'
        elif self.risk_level == 'medium':
            summary['recommendation'] = 'Standard monitoring; coaching recommended'
        else:
            summary['recommendation'] = 'Good compliance; continue current practices'
        
        return summary
    
    def action_view_violations(self):
        """Open all violations for this driver"""
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'truckguard.violation',
            'view_mode': 'list,form',
            'domain': [('driver_id', '=', self.driver_id.id)],
            'context': {'search_default_group_by_category': True},
            'name': f'Violations - {self.driver_id.name}',
        }
