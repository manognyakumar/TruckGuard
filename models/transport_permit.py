# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import timedelta
import uuid
import logging

_logger = logging.getLogger(__name__)


class TransportPermit(models.Model):
    _name = 'transport.permit'
    _description = 'Transport Permit'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    # Permit Identification
    permit_id = fields.Char(
        string='Permit ID',
        readonly=True,
        copy=False,
        tracking=True
    )
    
    name = fields.Char(
        string='Permit Name',
        compute='_compute_name',
        store=True
    )
    
    # Driver & Vehicle Selection
    driver_id = fields.Many2one(
        'hr.employee',
        string='Driver',
        required=True,
        tracking=True,
        domain="[('is_driver', '=', True)]"
    )
    
    vehicle_id = fields.Many2one(
        'fleet.vehicle',
        string='Vehicle',
        required=True,
        tracking=True,
        domain="[('active', '=', True)]"
    )
    
    # Trip Information
    trip_name = fields.Char(
        string='Trip Name',
        required=True,
        tracking=True
    )
    
    origin = fields.Char(
        string='Origin',
        required=True,
        tracking=True
    )
    
    destination = fields.Char(
        string='Destination',
        required=True,
        tracking=True
    )
    
    route_details = fields.Text(
        string='Route Details',
        help='Detailed route description including waypoints, stops, etc.'
    )
    
    planned_distance = fields.Float(
        string='Planned Distance (km)',
        tracking=True
    )
    
    estimated_duration = fields.Float(
        string='Estimated Duration (hours)',
        tracking=True
    )
    
    # Cargo Information
    cargo_type = fields.Selection([
        ('general', 'General Cargo'),
        ('perishable', 'Perishable Goods'),
        ('hazardous', 'Hazardous Materials'),
        ('fragile', 'Fragile Items'),
        ('bulk', 'Bulk Material'),
        ('livestock', 'Livestock'),
        ('other', 'Other')
    ], string='Cargo Type', required=True, tracking=True)
    
    cargo_description = fields.Text(
        string='Cargo Description',
        required=True
    )
    
    cargo_weight = fields.Float(
        string='Cargo Weight (tons)',
        tracking=True
    )
    
    cargo_value = fields.Monetary(
        string='Cargo Value',
        currency_field='currency_id',
        tracking=True
    )
    
    # Permit Status & Workflow
    permit_status = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted for Review'),
        ('under_review', 'Under Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('in_progress', 'Trip In Progress'),
        ('completed', 'Trip Completed'),
        ('cancelled', 'Cancelled')
    ], string='Permit Status', default='draft', required=True, tracking=True)
    
    compliance_status = fields.Selection([
        ('compliant', 'Compliant'),
        ('flagged', 'Flagged'),
        ('under_review', 'Under Review'),
        ('cleared', 'Cleared')
    ], string='Compliance Status', default='under_review', tracking=True)
    
    # Risk Analysis
    risk_score = fields.Float(
        string='Risk Score (%)',
        tracking=True,
        readonly=True,
        help='AI-calculated risk score based on driver history and trip details'
    )
    
    risk_level = fields.Selection([
        ('low', 'Low Risk'),
        ('medium', 'Medium Risk'),
        ('high', 'High Risk'),
        ('critical', 'Critical Risk')
    ], string='Risk Level', compute='_compute_risk_level', store=True, tracking=True)
    
    # Driver History (for risk calculation)
    driver_violation_points = fields.Integer(
        string='Driver Violation Points',
        compute='_compute_driver_statistics',
        store=True,
        help='Cumulative violation points from Table 2'
    )
    
    driver_trip_count = fields.Integer(
        string='Driver Total Trips',
        compute='_compute_driver_statistics',
        store=True
    )
    
    driver_recent_violations = fields.Integer(
        string='Recent Violations (Last 30 Days)',
        compute='_compute_driver_statistics',
        store=True
    )
    
    # Dates & Schedule
    permit_date = fields.Date(
        string='Application Date',
        default=lambda self: fields.Date.context_today(self),
        readonly=True,
        tracking=True
    )
    
    scheduled_start_date = fields.Datetime(
        string='Scheduled Start',
        required=True,
        tracking=True
    )
    
    scheduled_end_date = fields.Datetime(
        string='Scheduled End',
        required=True,
        tracking=True
    )
    
    actual_start_date = fields.Datetime(
        string='Actual Start',
        readonly=True,
        tracking=True
    )
    
    actual_end_date = fields.Datetime(
        string='Actual End',
        readonly=True,
        tracking=True
    )
    
    expiry_date = fields.Date(
        string='Permit Expiry Date',
        compute='_compute_expiry_date',
        store=True,
        tracking=True
    )
    
    # Approval Workflow
    submitted_by = fields.Many2one(
        'res.users',
        string='Submitted By',
        readonly=True,
        default=lambda self: self.env.user
    )
    
    reviewed_by = fields.Many2one(
        'res.users',
        string='Reviewed By',
        readonly=True,
        tracking=True
    )
    
    approved_by = fields.Many2one(
        'res.users',
        string='Approved By',
        readonly=True,
        tracking=True
    )
    
    approval_date = fields.Datetime(
        string='Approval Date',
        readonly=True,
        tracking=True
    )
    
    rejection_reason = fields.Text(
        string='Rejection Reason',
        tracking=True
    )
    
    manager_notes = fields.Text(
        string='Manager Notes',
        tracking=True
    )
    
    # Trip Execution Tracking
    current_location = fields.Char(
        string='Current Location',
        help='Real-time location during trip'
    )
    
    checkpoints_passed = fields.Integer(
        string='Checkpoints Passed',
        default=0
    )
    
    # Post-Trip Data
    actual_distance = fields.Float(
        string='Actual Distance (km)',
        readonly=True
    )
    
    fuel_consumed = fields.Float(
        string='Fuel Consumed (liters)',
        readonly=True
    )
    
    trip_violations = fields.One2many(
        'truckguard.truck.inspection',
        'permit_id',
        string='Violations During Trip',
        help='Violations recorded during this trip'
    )
    
    violation_count = fields.Integer(
        string='Violations Count',
        compute='_compute_violation_count',
        store=True
    )
    
    notes = fields.Text(string='Additional Notes')
    
    # Company & Currency
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )
    
    currency_id = fields.Many2one(
        'res.currency',
        related='company_id.currency_id',
        string='Currency'
    )
    
    # Computed Fields
    @api.depends('permit_id', 'trip_name')
    def _compute_name(self):
        for record in self:
            if record.permit_id and record.trip_name:
                record.name = f"{record.permit_id} - {record.trip_name}"
            elif record.permit_id:
                record.name = record.permit_id
            else:
                record.name = 'New Permit'
    
    @api.depends('scheduled_end_date')
    def _compute_expiry_date(self):
        for record in self:
            if record.scheduled_end_date:
                # Permit expires 1 day after scheduled end
                record.expiry_date = fields.Date.to_date(record.scheduled_end_date) + timedelta(days=1)
            else:
                record.expiry_date = False
    
    @api.depends('risk_score')
    def _compute_risk_level(self):
        for record in self:
            if record.risk_score < 25:
                record.risk_level = 'low'
            elif record.risk_score < 50:
                record.risk_level = 'medium'
            elif record.risk_score < 75:
                record.risk_level = 'high'
            else:
                record.risk_level = 'critical'
    
    @api.depends('driver_id')
    def _compute_driver_statistics(self):
        """Compute driver statistics for risk analysis"""
        for record in self:
            if record.driver_id:
                # Get all inspections for this driver
                inspections = self.env['truckguard.truck.inspection'].search([
                    ('driver_id', '=', record.driver_id.id)
                ])
                
                # TODO: When Table 2 (violations) is integrated, fetch cumulative points
                # For now, calculate based on inspections
                record.driver_violation_points = len(inspections.filtered(
                    lambda i: i.inspection_status in ['failed', 'critical']
                ))
                
                # Count total trips from completed permits
                completed_permits = self.env['transport.permit'].search([
                    ('driver_id', '=', record.driver_id.id),
                    ('permit_status', '=', 'completed')
                ])
                record.driver_trip_count = len(completed_permits)
                
                # Recent violations (last 30 days)
                thirty_days_ago = fields.Date.today() - timedelta(days=30)
                recent_inspections = inspections.filtered(
                    lambda i: i.inspection_date and i.inspection_date >= thirty_days_ago
                )
                record.driver_recent_violations = len(recent_inspections.filtered(
                    lambda i: i.inspection_status in ['failed', 'critical']
                ))
            else:
                record.driver_violation_points = 0
                record.driver_trip_count = 0
                record.driver_recent_violations = 0
    
    @api.depends('trip_violations')
    def _compute_violation_count(self):
        for record in self:
            record.violation_count = len(record.trip_violations)
    
    # Onchange Methods
    @api.onchange('driver_id')
    def _onchange_driver_id(self):
        """Trigger risk calculation when driver changes"""
        if self.driver_id:
            self._calculate_risk_score()
    
    @api.onchange('cargo_type', 'cargo_weight')
    def _onchange_cargo(self):
        """Trigger risk recalculation when cargo details change"""
        if self.driver_id:
            self._calculate_risk_score()
    
    # Risk Calculation Method
    def _calculate_risk_score(self):
        """
        Calculate AI-based risk score based on:
        - Driver's cumulative violation points (from Table 2 - future)
        - Driver's trip history
        - Recent violations
        - Cargo type (hazardous increases risk)
        - Route complexity
        """
        self.ensure_one()
        
        if not self.driver_id:
            self.risk_score = 0
            return
        
        # Base risk score components
        risk_components = []
        
        # 1. Violation Points Risk (0-40 points)
        # TODO: When Table 2 is integrated, use actual cumulative points
        violation_risk = min(self.driver_violation_points * 5, 40)
        risk_components.append(violation_risk)
        
        # 2. Recent Violations Risk (0-20 points)
        recent_violation_risk = min(self.driver_recent_violations * 10, 20)
        risk_components.append(recent_violation_risk)
        
        # 3. Experience Risk (0-15 points) - Less trips = higher risk
        if self.driver_trip_count == 0:
            experience_risk = 15
        elif self.driver_trip_count < 5:
            experience_risk = 10
        elif self.driver_trip_count < 20:
            experience_risk = 5
        else:
            experience_risk = 0
        risk_components.append(experience_risk)
        
        # 4. Cargo Risk (0-15 points)
        cargo_risk_map = {
            'general': 0,
            'perishable': 5,
            'fragile': 5,
            'bulk': 3,
            'livestock': 7,
            'hazardous': 15,
            'other': 3
        }
        cargo_risk = cargo_risk_map.get(self.cargo_type, 0)
        risk_components.append(cargo_risk)
        
        # 5. Weight Risk (0-10 points) - Overweight increases risk
        if self.cargo_weight and self.vehicle_id and hasattr(self.vehicle_id, 'capacity_in_tons'):
            if self.vehicle_id.capacity_in_tons:
                weight_ratio = self.cargo_weight / self.vehicle_id.capacity_in_tons
                if weight_ratio > 1.0:
                    weight_risk = 10  # Overweight
                elif weight_ratio > 0.9:
                    weight_risk = 5  # Near capacity
                else:
                    weight_risk = 0
            else:
                weight_risk = 0
        else:
            weight_risk = 0
        risk_components.append(weight_risk)
        
        # Calculate total risk score
        total_risk = sum(risk_components)
        self.risk_score = min(total_risk, 100)  # Cap at 100
        
        _logger.info(f"Risk Score Calculated for Permit {self.permit_id}: {self.risk_score}% "
                    f"(Violations: {violation_risk}, Recent: {recent_violation_risk}, "
                    f"Experience: {experience_risk}, Cargo: {cargo_risk}, Weight: {weight_risk})")
    
    # CRUD & Workflow Methods
    @api.model_create_multi
    def create(self, vals_list):
        """Generate unique permit ID on creation"""
        for vals in vals_list:
            if not vals.get('permit_id'):
                vals['permit_id'] = self.env['ir.sequence'].next_by_code('transport.permit') or \
                                   f"PERMIT-{uuid.uuid4().hex[:12].upper()}"
            
            if not vals.get('permit_status'):
                vals['permit_status'] = 'draft'
        
        permits = super(TransportPermit, self).create(vals_list)
        
        # Calculate risk score after creation
        for permit in permits:
            permit._calculate_risk_score()
        
        return permits
    
    def write(self, vals):
        """Recalculate risk if relevant fields change"""
        result = super(TransportPermit, self).write(vals)
        
        # Recalculate risk if driver or cargo changes
        if any(field in vals for field in ['driver_id', 'cargo_type', 'cargo_weight', 'vehicle_id']):
            for record in self:
                record._calculate_risk_score()
        
        return result
    
    # Workflow Action Methods
    def action_submit_for_review(self):
        """Driver submits permit application for manager review"""
        self.ensure_one()
        
        # Validation
        if not all([self.trip_name, self.origin, self.destination, self.cargo_type, self.cargo_description]):
            raise UserError(_('Please fill in all required trip and cargo information before submitting.'))
        
        if not self.scheduled_start_date or not self.scheduled_end_date:
            raise UserError(_('Please specify scheduled start and end dates.'))
        
        # Calculate final risk score
        self._calculate_risk_score()
        
        self.write({
            'permit_status': 'submitted',
            'compliance_status': 'under_review',
            'submitted_by': self.env.user.id
        })
        
        # Send notification to managers
        self._notify_managers_new_permit()
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Permit Submitted'),
                'message': _('Permit %s has been submitted for manager review. Risk Score: %.1f%%') % (self.permit_id, self.risk_score),
                'type': 'success',
                'sticky': False,
            }
        }
    
    def action_start_review(self):
        """Manager starts reviewing the permit"""
        self.ensure_one()
        
        if self.permit_status != 'submitted':
            raise UserError(_('Only submitted permits can be reviewed.'))
        
        self.write({
            'permit_status': 'under_review',
            'reviewed_by': self.env.user.id
        })
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Review Started'),
                'message': _('You are now reviewing permit %s') % self.permit_id,
                'type': 'info',
            }
        }
    
    def action_approve(self):
        """Manager approves the permit"""
        self.ensure_one()
        
        if self.permit_status not in ['submitted', 'under_review']:
            raise UserError(_('Only submitted or under-review permits can be approved.'))
        
        self.write({
            'permit_status': 'approved',
            'compliance_status': 'compliant',
            'approved_by': self.env.user.id,
            'approval_date': fields.Datetime.now(),
            'reviewed_by': self.env.user.id if not self.reviewed_by else self.reviewed_by.id
        })
        
        # Send approval notification to driver
        self._send_approval_notification()
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Permit Approved'),
                'message': _('Permit %s has been approved. Driver will be notified.') % self.permit_id,
                'type': 'success',
                'sticky': False,
            }
        }
    
    def action_reject(self):
        """Manager rejects the permit - opens wizard for reason"""
        self.ensure_one()
        
        return {
            'name': _('Reject Permit'),
            'type': 'ir.actions.act_window',
            'res_model': 'transport.permit',
            'view_mode': 'form',
            'view_id': self.env.ref('truckguard.view_transport_permit_reject_wizard').id,
            'res_id': self.id,
            'target': 'new',
            'context': {'default_permit_status': 'rejected'}
        }
    
    def action_confirm_rejection(self):
        """Confirm rejection with reason"""
        self.ensure_one()
        
        if not self.rejection_reason:
            raise UserError(_('Please provide a rejection reason.'))
        
        self.write({
            'permit_status': 'rejected',
            'compliance_status': 'flagged',
            'reviewed_by': self.env.user.id if not self.reviewed_by else self.reviewed_by.id
        })
        
        # Send rejection notification to driver
        self._send_rejection_notification()
        
        return {'type': 'ir.actions.act_window_close'}
    
    def action_start_trip(self):
        """Driver starts the trip - changes vehicle status"""
        self.ensure_one()
        
        if self.permit_status != 'approved':
            raise UserError(_('Only approved permits can start a trip.'))
        
        self.write({
            'permit_status': 'in_progress',
            'actual_start_date': fields.Datetime.now()
        })
        
        # Update vehicle status to in_use
        if self.vehicle_id and hasattr(self.vehicle_id, 'operational_status'):
            self.vehicle_id.operational_status = 'in_use'
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Trip Started'),
                'message': _('Trip for permit %s has started. Safe travels!') % self.permit_id,
                'type': 'success',
            }
        }
    
    def action_complete_trip(self):
        """Driver completes the trip - updates statistics"""
        self.ensure_one()
        
        if self.permit_status != 'in_progress':
            raise UserError(_('Only in-progress trips can be completed.'))
        
        self.write({
            'permit_status': 'completed',
            'actual_end_date': fields.Datetime.now()
        })
        
        # Update vehicle status back to available
        if self.vehicle_id and hasattr(self.vehicle_id, 'operational_status'):
            self.vehicle_id.operational_status = 'available'
            
            # Update trip statistics on vehicle
            if hasattr(self.vehicle_id, 'trip_count'):
                self.vehicle_id.trip_count += 1
            
            if self.actual_distance and hasattr(self.vehicle_id, 'total_distance'):
                self.vehicle_id.total_distance += self.actual_distance
        
        # Check if there were violations during trip
        if self.violation_count > 0:
            self.compliance_status = 'flagged'
        else:
            self.compliance_status = 'cleared'
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Trip Completed'),
                'message': _('Trip for permit %s has been completed successfully.') % self.permit_id,
                'type': 'success',
            }
        }
    
    def action_cancel(self):
        """Cancel the permit"""
        self.ensure_one()
        
        if self.permit_status in ['completed', 'in_progress']:
            raise UserError(_('Cannot cancel completed or in-progress permits.'))
        
        self.write({
            'permit_status': 'cancelled'
        })
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Permit Cancelled'),
                'message': _('Permit %s has been cancelled.') % self.permit_id,
                'type': 'warning',
            }
        }
    
    # Notification Methods
    def _notify_managers_new_permit(self):
        """Send notification to managers about new permit submission"""
        self.ensure_one()
        
        try:
            # Get users in Fleet Manager group - try to find them
            # In Odoo, res.groups has users through implicit_ids or users field depending on version
            manager_group = self.env.ref('fleet.fleet_group_manager', raise_if_not_found=False)
            if not manager_group:
                _logger.warning("Fleet manager group not found, skipping notifications")
                return
            
            # Try to get users - the field might be 'users' in some Odoo versions
            managers = self.env['res.users'].search([]).filtered(
                lambda u: manager_group.id in u.groups_id.ids if hasattr(u, 'groups_id') else False
            )
            
            if not managers:
                _logger.info("No fleet managers found to notify")
                return
            
            for manager in managers:
                self.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=manager.id,
                    summary=f'Review Permit: {self.permit_id}',
                    note=f'New permit submitted by {self.driver_id.name}. Risk Score: {self.risk_score:.1f}%'
                )
            _logger.info(f"Notified {len(managers)} fleet managers about permit {self.permit_id}")
        except Exception as e:
            # Don't block permit submission if notification fails
            _logger.warning(f"Failed to notify managers for permit {self.permit_id}: {str(e)}")
            pass
    
    def _send_approval_notification(self):
        """Send approval notification to driver"""
        self.ensure_one()
        
        if not self.driver_id.work_email:
            return
        
        template = self.env.ref('truckguard.email_template_permit_approved', raise_if_not_found=False)
        if template:
            try:
                template.send_mail(self.id, force_send=True)
            except Exception as e:
                _logger.warning(f"Failed to send permit approval email: {str(e)}")
    
    def _send_rejection_notification(self):
        """Send rejection notification to driver"""
        self.ensure_one()
        
        if not self.driver_id.work_email:
            return
        
        template = self.env.ref('truckguard.email_template_permit_rejected', raise_if_not_found=False)
        if template:
            try:
                template.send_mail(self.id, force_send=True)
            except Exception as e:
                _logger.warning(f"Failed to send permit rejection email: {str(e)}")
    
    def _send_permit_notification(self):
        """Send permit notification email to driver (generic)"""
        self.ensure_one()
        
        if not self.driver_id.work_email:
            return
        
        template = self.env.ref('truckguard.email_template_permit_created', raise_if_not_found=False)
        
        if template:
            try:
                template.send_mail(self.id, force_send=True)
            except Exception as e:
                _logger.warning(f"Failed to send permit email: {str(e)}")
    
    def action_view_driver_details(self):
        """Open driver details in a popup/modal"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.employee',
            'res_id': self.driver_id.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def action_view_vehicle_details(self):
        """Open vehicle details"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'fleet.vehicle',
            'res_id': self.vehicle_id.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def action_view_violations(self):
        """View violations that occurred during this trip"""
        self.ensure_one()
        return {
            'name': _('Trip Violations'),
            'type': 'ir.actions.act_window',
            'res_model': 'truckguard.truck.inspection',
            'view_mode': 'tree,form',
            'domain': [('permit_id', '=', self.id)],
            'context': {'default_permit_id': self.id}
        }
