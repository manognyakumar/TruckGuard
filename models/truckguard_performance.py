# -*- coding: utf-8 -*-

from odoo import models, fields, api


class TruckGuardPerformance(models.Model):
    _name = 'truckguard.performance'
    _description = 'Driver Performance Review'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'review_date desc'

    name = fields.Char(string='Review Title', required=True, tracking=True)
    driver_id = fields.Many2one('truckguard.truckguard', string='Driver', required=True, tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', related='driver_id.employee_id', store=True)
    reviewer_id = fields.Many2one('res.users', string='Reviewer', default=lambda self: self.env.user, tracking=True)
    review_date = fields.Date(string='Review Date', default=fields.Date.today, required=True, tracking=True)
    
    # Performance Ratings (1-5 scale)
    safety_rating = fields.Selection([
        ('1', '1 - Poor'),
        ('2', '2 - Below Average'),
        ('3', '3 - Average'),
        ('4', '4 - Good'),
        ('5', '5 - Excellent'),
    ], string='Safety Performance', tracking=True)
    
    punctuality_rating = fields.Selection([
        ('1', '1 - Poor'),
        ('2', '2 - Below Average'),
        ('3', '3 - Average'),
        ('4', '4 - Good'),
        ('5', '5 - Excellent'),
    ], string='Punctuality', tracking=True)
    
    driving_skill_rating = fields.Selection([
        ('1', '1 - Poor'),
        ('2', '2 - Below Average'),
        ('3', '3 - Average'),
        ('4', '4 - Good'),
        ('5', '5 - Excellent'),
    ], string='Driving Skills', tracking=True)
    
    customer_service_rating = fields.Selection([
        ('1', '1 - Poor'),
        ('2', '2 - Below Average'),
        ('3', '3 - Average'),
        ('4', '4 - Good'),
        ('5', '5 - Excellent'),
    ], string='Customer Service', tracking=True)
    
    vehicle_maintenance_rating = fields.Selection([
        ('1', '1 - Poor'),
        ('2', '2 - Below Average'),
        ('3', '3 - Average'),
        ('4', '4 - Good'),
        ('5', '5 - Excellent'),
    ], string='Vehicle Maintenance', tracking=True)
    
    overall_rating = fields.Float(string='Overall Rating', compute='_compute_overall_rating', store=True)
    
    strengths = fields.Text(string='Strengths')
    areas_for_improvement = fields.Text(string='Areas for Improvement')
    action_plan = fields.Text(string='Action Plan')
    comments = fields.Text(string='Additional Comments')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('completed', 'Completed'),
    ], string='Status', default='draft', tracking=True)
    
    @api.depends('safety_rating', 'punctuality_rating', 'driving_skill_rating', 
                 'customer_service_rating', 'vehicle_maintenance_rating')
    def _compute_overall_rating(self):
        for record in self:
            ratings = []
            for rating_field in ['safety_rating', 'punctuality_rating', 'driving_skill_rating',
                                'customer_service_rating', 'vehicle_maintenance_rating']:
                rating_value = record[rating_field]
                if rating_value:
                    ratings.append(int(rating_value))
            
            if ratings:
                record.overall_rating = sum(ratings) / len(ratings)
            else:
                record.overall_rating = 0.0
    
    def action_submit(self):
        """Submit the performance review"""
        self.write({'state': 'submitted'})
        return True
    
    def action_complete(self):
        """Mark the performance review as completed"""
        self.write({'state': 'completed'})
        return True
    
    def action_reset_to_draft(self):
        """Reset to draft"""
        self.write({'state': 'draft'})
        return True
