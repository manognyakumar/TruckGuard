# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import datetime, timedelta

class ViolationsPermitBridge(models.Model):
    """
    Violations ↔ Permits Integration Bridge
    
    Purpose:
    This module provides the interface between Violations and Permits.
    When your permit system calls predict_permit_approval(), it will use
    this bridge to fetch driver risk scores.
    
    Your friend's code should call:
        bridge = env['violations.permit.bridge']
        risk_score = bridge.get_driver_risk_for_permit(driver_id, permit_context)
    """
    
    _name = 'violations.permit.bridge'
    _description = 'Violations-Permits Integration Interface'
    
    @api.model
    def get_driver_risk_for_permit(self, driver_id, permit_context=None):
        """
        MAIN INTEGRATION POINT for Permit Predictor
        
        Called by: permit.py → predict_permit_approval(driver_id)
        
        Args:
            driver_id: HR employee ID
            permit_context: {
                'route_distance': 500,      # km
                'cargo_type': 'hazmat',
                'trip_date': '2025-01-15',
            }
        
        Returns:
            {
                'driver_id': 1,
                'risk_score': 35,           # 0-100
                'risk_level': 'high',       # low/medium/high/critical
                'reason': 'Explanation',
                'recommendation': 'approve/review/reject',
                'violations_6m': 6,
                'violation_details': {...},
                'adjustment_factors': {...},
            }
        """
        
        # Get driver aggregation
        agg = self.env['truckguard.violations.aggregation'].search(
            [('driver_id', '=', driver_id)],
            limit=1
        )
        
        if not agg:
            return {
                'driver_id': driver_id,
                'risk_score': 0,
                'risk_level': 'low',
                'reason': 'No violation history',
                'recommendation': 'approve',
                'violations_6m': 0,
                'violation_details': {},
            }
        
        risk_data = agg.get_risk_score_for_permit()
        
        # Apply context adjustments
        adjustment_factors = {}
        
        if permit_context:
            # Increase risk if long-distance hazmat route
            if permit_context.get('cargo_type') == 'hazmat':
                risk_data['score'] += 10
                adjustment_factors['hazmat_route'] = '+10'
            
            if permit_context.get('route_distance', 0) > 800:
                risk_data['score'] += 5
                adjustment_factors['long_distance'] = '+5'
        
        # Determine recommendation
        score = risk_data['score']
        if score >= 50:
            recommendation = 'reject'
            reason = f'Critical risk level: {score} points. Driver requires retraining.'
        elif score >= 26:
            recommendation = 'review'
            reason = f'High risk level: {score} points. Requires manager approval.'
        elif score >= 11:
            recommendation = 'approve_with_monitoring'
            reason = f'Medium risk level: {score} points. Standard approval.'
        else:
            recommendation = 'approve'
            reason = f'Low risk level: {score} points. Safe to approve.'
        
        return {
            'driver_id': driver_id,
            'risk_score': risk_data['score'],
            'risk_level': risk_data['risk_level'],
            'reason': reason,
            'recommendation': recommendation,
            'violations_6m': risk_data['violation_count'],
            'violation_details': risk_data['details'],
            'adjustment_factors': adjustment_factors,
        }
    
    @api.model
    def get_driver_performance_summary(self, driver_id):
        """
        Build HR dashboard data for driver performance
        
        Used by: HR dashboards, driver profile views
        """
        agg = self.env['truckguard.violations.aggregation'].search(
            [('driver_id', '=', driver_id)],
            limit=1
        )
        
        if not agg:
            return {'driver_id': driver_id, 'status': 'no_data'}
        
        return agg.get_driver_performance_summary()
    
    @api.model
    def link_violation_to_trip(self, violation_id, trip_ref_id):
        """
        Link existing violation to a trip after the fact
        
        Called when: violation discovered during trip execution
        """
        violation = self.env['truckguard.violation'].browse(violation_id)
        violation.trip_ref_id = trip_ref_id
    
    @api.model
    def get_trip_risk_summary(self, trip_ref_id):
        """
        Get all violations that occurred during a specific trip
        
        Used by: Trip/Permit completion workflow
        Returns: Summary of violations for that trip
        """
        violations = self.env['truckguard.violation'].search([
            ('trip_ref_id', '=', trip_ref_id),
            ('state', '!=', 'cancelled'),
        ])
        
        summary = {
            'trip_id': trip_ref_id,
            'violation_count': len(violations),
            'violations': [
                {
                    'id': v.id,
                    'category': v.category,
                    'driver': v.driver_id.name,
                    'date': v.date,
                    'description': v.description,
                }
                for v in violations
            ],
            'affected_drivers': list(set(v.driver_id.id for v in violations)),
        }
        
        return summary
