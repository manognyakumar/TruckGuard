# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class TruckGuardDriverExpense(models.Model):
    """
    Driver Expense Claims integrated with Accounting
    
    Creates actual accounting journal entries for driver expenses.
    Supports advance payments, expense reimbursements, and fine deductions.
    """
    _name = 'truckguard.driver.expense'
    _description = 'Driver Expense Claim'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    # === Basic Information ===
    name = fields.Char(string='Reference', required=True, copy=False, 
                       readonly=True, default='New', tracking=True)
    date = fields.Date(string='Expense Date', required=True, 
                      default=fields.Date.today, tracking=True)
    driver_id = fields.Many2one('truckguard.truckguard', 
                               string='Driver', required=True, tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Employee',
                                 related='driver_id.employee_id', store=True)
    
    # === Expense Details ===
    expense_type = fields.Selection([
        ('fuel', 'Fuel Expense'),
        ('maintenance', 'Vehicle Maintenance'),
        ('toll', 'Toll Charges'),
        ('parking', 'Parking Fees'),
        ('meal', 'Meal Allowance'),
        ('accommodation', 'Accommodation'),
        ('advance', 'Advance Payment'),
        ('other', 'Other Expense'),
    ], string='Expense Type', required=True, tracking=True)
    
    description = fields.Text(string='Description', required=True)
    
    # === Financial Details ===
    amount = fields.Monetary(string='Amount', required=True, 
                            currency_field='currency_id', tracking=True)
    currency_id = fields.Many2one('res.currency', string='Currency',
                                 default=lambda self: self.env.company.currency_id)
    
    # === Accounting Integration ===
    move_id = fields.Many2one('account.move', string='Journal Entry', 
                             readonly=True, copy=False)
    move_state = fields.Selection(related='move_id.state', string='Entry Status', store=True)
    
    payment_id = fields.Many2one('account.payment', string='Payment', 
                                readonly=True, copy=False)
    
    # === Payment Status ===
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('posted', 'Posted to Accounting'),
        ('paid', 'Paid'),
        ('rejected', 'Rejected'),
    ], string='Status', default='draft', required=True, tracking=True)
    
    # === Approval Details ===
    approved_by = fields.Many2one('res.users', string='Approved By', 
                                 readonly=True, tracking=True)
    approved_date = fields.Date(string='Approval Date', readonly=True)
    rejection_reason = fields.Text(string='Rejection Reason')
    
    # === Additional Details ===
    notes = fields.Text(string='Internal Notes')
    attachment_ids = fields.Many2many('ir.attachment', string='Receipts')
    
    company_id = fields.Many2one('res.company', string='Company',
                                default=lambda self: self.env.company)
    
    @api.model_create_multi
    def create(self, vals_list):
        """Generate sequence number for new records."""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'truckguard.driver.expense') or 'EXP/NEW'
        return super(TruckGuardDriverExpense, self).create(vals_list)
    
    def action_submit(self):
        """Submit expense for approval."""
        self.write({'state': 'submitted'})
        return True
    
    def action_approve(self):
        """Approve expense claim."""
        self.write({
            'state': 'approved',
            'approved_by': self.env.user.id,
            'approved_date': fields.Date.today()
        })
        return True
    
    def action_post_to_accounting(self):
        """Create accounting journal entry for the expense."""
        for record in self:
            if record.state != 'approved':
                raise UserError(_('Only approved expenses can be posted to accounting.'))
            
            if not record.move_id:
                move_vals = record._prepare_move_vals()
                move = self.env['account.move'].create(move_vals)
                move.action_post()
                record.write({
                    'move_id': move.id,
                    'state': 'posted'
                })
        return True
    
    def _prepare_move_vals(self):
        """Prepare values for creating journal entry."""
        self.ensure_one()
        
        # Get expense account
        expense_account = self.env['account.account'].search([
            ('code', '=like', '6%'),
            ('account_type', '=', 'expense')
        ], limit=1)
        
        # Get payable account for driver
        payable_account = self.env['account.account'].search([
            ('account_type', '=', 'liability_payable')
        ], limit=1)
        
        if not expense_account or not payable_account:
            raise UserError(_('Please configure expense and payable accounts in your chart of accounts.'))
        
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
                # Debit: Expense Account
                (0, 0, {
                    'name': f"{self.expense_type} - {self.driver_id.name}",
                    'account_id': expense_account.id,
                    'debit': self.amount,
                    'credit': 0.0,
                    'partner_id': self.employee_id.work_contact_id.id if self.employee_id and self.employee_id.work_contact_id else False,
                }),
                # Credit: Payable Account
                (0, 0, {
                    'name': f"Driver Payable - {self.driver_id.name}",
                    'account_id': payable_account.id,
                    'debit': 0.0,
                    'credit': self.amount,
                    'partner_id': self.employee_id.work_contact_id.id if self.employee_id and self.employee_id.work_contact_id else False,
                })
            ]
        }
    
    def action_create_payment(self):
        """Create payment for the expense."""
        self.ensure_one()
        if self.state != 'posted':
            raise UserError(_('Expense must be posted to accounting before creating payment.'))
        
        payment_vals = {
            'payment_type': 'outbound',
            'partner_type': 'supplier',
            'partner_id': self.employee_id.work_contact_id.id if self.employee_id and self.employee_id.work_contact_id else False,
            'amount': self.amount,
            'currency_id': self.currency_id.id,
            'date': fields.Date.today(),
            'ref': self.name,
        }
        payment = self.env['account.payment'].create(payment_vals)
        payment.action_post()
        
        self.write({
            'payment_id': payment.id,
            'state': 'paid'
        })
        return True
    
    def action_reject(self):
        """Reject expense claim."""
        return {
            'name': _('Reject Expense'),
            'type': 'ir.actions.act_window',
            'res_model': 'truckguard.expense.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_expense_id': self.id}
        }
    
    def action_reset_to_draft(self):
        """Reset to draft."""
        if self.move_id:
            raise UserError(_('Cannot reset to draft after posting to accounting.'))
        self.write({'state': 'draft'})
        return True
