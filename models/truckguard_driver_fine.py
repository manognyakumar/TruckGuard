# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class TruckGuardDriverFine(models.Model):
    """
    Driver Fines & Penalties integrated with Payroll
    
    Tracks fines and violations with automatic salary deductions.
    Creates accounting entries for fine revenue.
    """
    _name = 'truckguard.driver.fine'
    _description = 'Driver Fine & Penalty'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    # === Basic Information ===
    name = fields.Char(string='Fine Reference', required=True, copy=False, 
                       readonly=True, default='New', tracking=True)
    date = fields.Date(string='Violation Date', required=True, 
                      default=fields.Date.today, tracking=True)
    driver_id = fields.Many2one('truckguard.truckguard', 
                               string='Driver', required=True, tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Employee',
                                 related='driver_id.employee_id', store=True)
    
    # === Violation Details ===
    violation_type = fields.Selection([
        ('speeding', 'Speeding Violation'),
        ('traffic', 'Traffic Violation'),
        ('parking', 'Illegal Parking'),
        ('accident', 'Accident (Driver Fault)'),
        ('vehicle_damage', 'Vehicle Damage'),
        ('fuel_misuse', 'Fuel Misuse'),
        ('late_delivery', 'Late Delivery'),
        ('policy_breach', 'Company Policy Breach'),
        ('safety', 'Safety Violation'),
        ('other', 'Other'),
    ], string='Violation Type', required=True, tracking=True)
    
    severity = fields.Selection([
        ('minor', 'Minor'),
        ('moderate', 'Moderate'),
        ('major', 'Major'),
        ('critical', 'Critical'),
    ], string='Severity', required=True, default='minor', tracking=True)
    
    location = fields.Char(string='Location')
    description = fields.Text(string='Violation Description', required=True)
    
    # === Financial Details ===
    fine_amount = fields.Monetary(string='Fine Amount', required=True, 
                                  currency_field='currency_id', tracking=True)
    currency_id = fields.Many2one('res.currency', string='Currency',
                                 default=lambda self: self.env.company.currency_id)
    
    deduction_type = fields.Selection([
        ('full', 'Full Payment (One-time)'),
        ('installment', 'Installment Deduction'),
    ], string='Deduction Type', default='full', required=True)
    
    installment_count = fields.Integer(string='Number of Installments', default=1)
    installment_amount = fields.Monetary(string='Installment Amount', 
                                        compute='_compute_installment_amount', store=True)
    
    # === Accounting Integration ===
    move_id = fields.Many2one('account.move', string='Journal Entry', 
                             readonly=True, copy=False)
    move_state = fields.Selection(related='move_id.state', string='Entry Status', store=True)
    
    # === Status & Payment ===
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('approved', 'Approved'),
        ('deducted', 'Deducted from Salary'),
        ('paid', 'Paid Externally'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, tracking=True)
    
    deduction_date = fields.Date(string='Deduction Date', readonly=True)
    payment_reference = fields.Char(string='Payment Reference')
    
    # === Approval & Review ===
    approved_by = fields.Many2one('res.users', string='Approved By', 
                                 readonly=True, tracking=True)
    approved_date = fields.Date(string='Approval Date', readonly=True)
    
    # === Additional Details ===
    ticket_number = fields.Char(string='Ticket/Citation Number')
    authority = fields.Char(string='Issuing Authority')
    notes = fields.Text(string='Internal Notes')
    attachment_ids = fields.Many2many('ir.attachment', string='Evidence/Documents')
    
    company_id = fields.Many2one('res.company', string='Company',
                                default=lambda self: self.env.company)
    
    # === Warning System ===
    warning_count = fields.Integer(string='Driver Warning Count',
                                   compute='_compute_warning_count')
    
    @api.depends('fine_amount', 'installment_count')
    def _compute_installment_amount(self):
        """Calculate installment amount."""
        for record in self:
            if record.installment_count > 0:
                record.installment_amount = record.fine_amount / record.installment_count
            else:
                record.installment_amount = record.fine_amount
    
    def _compute_warning_count(self):
        """Count total warnings/fines for this driver."""
        for record in self:
            record.warning_count = self.search_count([
                ('driver_id', '=', record.driver_id.id),
                ('state', 'not in', ['draft', 'cancelled'])
            ])
    
    @api.model_create_multi
    def create(self, vals_list):
        """Generate sequence number for new records."""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'truckguard.driver.fine') or 'FINE/NEW'
        return super(TruckGuardDriverFine, self).create(vals_list)
    
    def action_confirm(self):
        """Confirm the fine."""
        self.write({'state': 'confirmed'})
        # Send notification to driver
        return True
    
    def action_approve(self):
        """Approve fine for processing."""
        self.write({
            'state': 'approved',
            'approved_by': self.env.user.id,
            'approved_date': fields.Date.today()
        })
        return True
    
    def action_post_to_accounting(self):
        """Create accounting journal entry for the fine."""
        for record in self:
            if record.state != 'approved':
                raise UserError(_('Only approved fines can be posted to accounting.'))
            
            if not record.move_id:
                # Create journal entry
                move_vals = record._prepare_fine_move_vals()
                move = self.env['account.move'].create(move_vals)
                move.action_post()
                record.write({
                    'move_id': move.id,
                    'state': 'deducted',
                    'deduction_date': fields.Date.today()
                })
        return True
    
    def _prepare_fine_move_vals(self):
        """Prepare values for creating fine journal entry."""
        self.ensure_one()
        
        # Get fine revenue account - try specific search first, then fallback
        revenue_account = self.env['account.account'].search([
            ('code', '=like', '7%'),
            ('account_type', '=', 'income_other')
        ], limit=1)
        
        if not revenue_account:
            # Fallback: try any income account
            revenue_account = self.env['account.account'].search([
                ('account_type', 'in', ['income_other', 'income'])
            ], limit=1)
        
        # Get receivable account (driver owes the company)
        receivable_account = self.env['account.account'].search([
            ('account_type', '=', 'asset_receivable')
        ], limit=1)
        
        if not revenue_account or not receivable_account:
            raise UserError(_('Please configure revenue and receivable accounts in your chart of accounts.'))
        
        # Get a journal - try general first, then miscellaneous, then any journal
        journal = self.env['account.journal'].search([
            ('type', '=', 'general')
        ], limit=1)
        
        if not journal:
            journal = self.env['account.journal'].search([
                ('type', 'in', ['general', 'miscellaneous'])
            ], limit=1)
        
        if not journal:
            journal = self.env['account.journal'].search([], limit=1)
        
        if not journal:
            raise UserError(_('Please create at least one journal in your accounting configuration.'))
        
        return {
            'ref': self.name,
            'date': self.date,
            'journal_id': journal.id,
            'line_ids': [
                # Debit: Receivable (Driver owes)
                (0, 0, {
                    'name': f"{self.violation_type} Fine - {self.driver_id.name}",
                    'account_id': receivable_account.id,
                    'debit': self.fine_amount,
                    'credit': 0.0,
                    'partner_id': self.employee_id.work_contact_id.id if self.employee_id and self.employee_id.work_contact_id else False,
                }),
                # Credit: Revenue
                (0, 0, {
                    'name': f"Fine Revenue - {self.violation_type}",
                    'account_id': revenue_account.id,
                    'debit': 0.0,
                    'credit': self.fine_amount,
                })
            ]
        }
    
    def action_mark_paid_externally(self):
        """Mark fine as paid externally (not through salary deduction)."""
        self.write({'state': 'paid'})
        return True
    
    def action_cancel(self):
        """Cancel the fine."""
        if self.move_id:
            raise UserError(_('Cannot cancel fine after posting to accounting.'))
        self.write({'state': 'cancelled'})
        return True
    
    def action_reset_to_draft(self):
        """Reset to draft."""
        if self.move_id:
            raise UserError(_('Cannot reset to draft after posting to accounting.'))
        self.write({'state': 'draft'})
        return True
    
    def action_view_driver_fines(self):
        """View all fines for this driver."""
        return {
            'name': _('Driver Fines History'),
            'type': 'ir.actions.act_window',
            'res_model': 'truckguard.driver.fine',
            'view_mode': 'list,form',
            'domain': [('driver_id', '=', self.driver_id.id)],
            'context': {'default_driver_id': self.driver_id.id}
        }
