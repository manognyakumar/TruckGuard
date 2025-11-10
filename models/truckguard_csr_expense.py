# -*- coding: utf-8 -*-

from odoo import models, fields, api


class TruckGuardCSRExpense(models.Model):
    """
    CSR Expenses Management
    
    Tracks Corporate Social Responsibility expenses and driver-related costs.
    """
    _name = 'truckguard.csr.expense'
    _description = 'TruckGuard CSR Expense'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    # === Basic Information ===
    name = fields.Char(string='Reference', required=True, copy=False,
                       readonly=True, default='New', tracking=True)
    date = fields.Date(string='Date', required=True,
                      default=fields.Date.today, tracking=True)
    driver_id = fields.Many2one('truckguard.truckguard',
                               string='Driver', tracking=True)
    
    # === CSR Fund Link ===
    csr_fund_id = fields.Many2one('truckguard.csr.fund', string='CSR Fund Allocation',
                                   tracking=True, help='Link to CSR fund allocation')
    
    # === Expense Category ===
    category = fields.Selection([
        ('meal', 'Meal Allowance'),
        ('accommodation', 'Accommodation'),
        ('travel', 'Travel Expense'),
        ('uniform', 'Uniform'),
        ('training', 'Training'),
        ('medical', 'Medical'),
        ('bonus', 'Bonus'),
        ('overtime', 'Overtime Pay'),
        ('welfare', 'Welfare'),
        ('other', 'Other'),
    ], string='Category', required=True, tracking=True)
    
    # === Financial Details ===
    amount = fields.Monetary(string='Amount', required=True,
                            currency_field='currency_id', tracking=True)
    currency_id = fields.Many2one('res.currency', string='Currency',
                                 default=lambda self: self.env.company.currency_id)
    
    # === Approval & Payment Status ===
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('paid', 'Paid'),
        ('rejected', 'Rejected'),
    ], string='Status', default='draft', required=True, tracking=True)
    
    approved_by = fields.Many2one('res.users', string='Approved By',
                                 readonly=True, tracking=True)
    approved_date = fields.Date(string='Approval Date',
                               readonly=True, tracking=True)
    payment_date = fields.Date(string='Payment Date', tracking=True)
    
    # === Additional Details ===
    description = fields.Text(string='Description', required=True)
    notes = fields.Text(string='Internal Notes')
    attachment_ids = fields.Many2many('ir.attachment',
                                     string='Receipts/Documents')
    
    company_id = fields.Many2one('res.company', string='Company',
                                default=lambda self: self.env.company)
    
    @api.model_create_multi
    def create(self, vals_list):
        """Generate sequence number for new records."""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'truckguard.csr.expense') or 'CSR/NEW'
        return super(TruckGuardCSRExpense, self).create(vals_list)
    
    def action_submit(self):
        """Submit for approval."""
        self.write({'state': 'submitted'})
        return True
    
    def action_approve(self):
        """Approve the expense."""
        self.write({
            'state': 'approved',
            'approved_by': self.env.user.id,
            'approved_date': fields.Date.today()
        })
        return True
    
    def action_reject(self):
        """Reject the expense."""
        self.write({'state': 'rejected'})
        return True
    
    def action_mark_paid(self):
        """Mark as paid."""
        if self.state != 'approved':
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Cannot Mark as Paid',
                    'message': 'Only approved expenses can be marked as paid.',
                    'type': 'warning',
                    'sticky': False,
                }
            }
        
        self.write({
            'state': 'paid',
            'payment_date': fields.Date.today()
        })
        return True
    
    def action_reset_to_draft(self):
        """Reset to draft."""
        self.write({'state': 'draft'})
        return True
