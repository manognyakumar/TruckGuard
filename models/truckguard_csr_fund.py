# -*- coding: utf-8 -*-

from odoo import models, fields, api
import requests
import json


class TruckGuardCSRFund(models.Model):
    """CSR Fund Allocation and Impact Forecasting with AI"""
    _name = 'truckguard.csr.fund'
    _description = 'TruckGuard CSR Fund Allocation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'fiscal_year desc, id desc'

    # Basic Information
    name = fields.Char(string='Allocation Name', required=True, tracking=True)
    fiscal_year = fields.Char(string='Fiscal Year', required=True, tracking=True)
    
    # Budget Categories
    renewable_energy_budget = fields.Float(string='Renewable Energy (AED)', tracking=True)
    education_budget = fields.Float(string='Education (AED)', tracking=True)
    welfare_budget = fields.Float(string='Welfare (AED)', tracking=True)
    healthcare_budget = fields.Float(string='Healthcare (AED)', tracking=True)
    other_budget = fields.Float(string='Other CSR (AED)', tracking=True)
    
    # Actual Disbursements
    renewable_energy_actual = fields.Float(string='Renewable Energy Actual (AED)', tracking=True)
    education_actual = fields.Float(string='Education Actual (AED)', tracking=True)
    welfare_actual = fields.Float(string='Welfare Actual (AED)', tracking=True)
    healthcare_actual = fields.Float(string='Healthcare Actual (AED)', tracking=True)
    other_actual = fields.Float(string='Other CSR Actual (AED)', tracking=True)
    
    # Totals
    total_budget = fields.Float(string='Total Budget', compute='_compute_totals', store=True)
    total_actual = fields.Float(string='Total Actual', compute='_compute_totals', store=True)
    utilization_rate = fields.Float(string='Utilization %', compute='_compute_totals', store=True)
    
    # Link to CSR Expenses
    expense_ids = fields.One2many('truckguard.csr.expense', 'csr_fund_id', string='CSR Expenses')
    expense_count = fields.Integer(string='Expense Count', compute='_compute_expense_count')
    
    # Impact Metrics (Manual/Qualitative)
    renewable_energy_impact = fields.Text(string='Renewable Energy Impact Notes')
    education_impact = fields.Text(string='Education Impact Notes')
    welfare_impact = fields.Text(string='Welfare Impact Notes')
    healthcare_impact = fields.Text(string='Healthcare Impact Notes')
    other_impact = fields.Text(string='Other CSR Impact Notes')
    
    # Impact Ratings
    renewable_energy_rating = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent'),
    ], string='Renewable Energy Rating', tracking=True)
    
    education_rating = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent'),
    ], string='Education Rating', tracking=True)
    
    welfare_rating = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent'),
    ], string='Welfare Rating', tracking=True)
    
    healthcare_rating = fields.Selection([
        ('1', 'Poor'),
        ('2', 'Fair'),
        ('3', 'Good'),
        ('4', 'Very Good'),
        ('5', 'Excellent'),
    ], string='Healthcare Rating', tracking=True)
    
    # External Factors
    regulatory_changes = fields.Text(string='Regulatory Changes', help='Note any regulatory changes affecting CSR')
    market_conditions = fields.Text(string='Market Conditions', help='Economic and market conditions')
    external_factors = fields.Text(string='Other External Factors')
    
    # AI Forecast
    ai_forecast_result = fields.Text(string='AI Forecast Result', readonly=True, tracking=True)
    forecast_date = fields.Datetime(string='Last Forecast Date', readonly=True)
    forecast_status = fields.Selection([
        ('none', 'Not Forecasted'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('error', 'Error'),
    ], string='Forecast Status', default='none', readonly=True, tracking=True)
    
    # Status
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, tracking=True)
    
    active = fields.Boolean(string='Active', default=True)
    notes = fields.Text(string='Notes')
    
    company_id = fields.Many2one('res.company', string='Company', 
                                  default=lambda self: self.env.company)
    
    @api.depends('renewable_energy_budget', 'education_budget', 'welfare_budget', 
                 'healthcare_budget', 'other_budget',
                 'renewable_energy_actual', 'education_actual', 'welfare_actual',
                 'healthcare_actual', 'other_actual')
    def _compute_totals(self):
        """Calculate total budget, actual, and utilization rate"""
        for record in self:
            record.total_budget = (
                record.renewable_energy_budget +
                record.education_budget +
                record.welfare_budget +
                record.healthcare_budget +
                record.other_budget
            )
            
            record.total_actual = (
                record.renewable_energy_actual +
                record.education_actual +
                record.welfare_actual +
                record.healthcare_actual +
                record.other_actual
            )
            
            if record.total_budget > 0:
                record.utilization_rate = (record.total_actual / record.total_budget) * 100
            else:
                record.utilization_rate = 0.0
    
    @api.depends('expense_ids')
    def _compute_expense_count(self):
        """Count CSR expenses linked to this fund"""
        for record in self:
            record.expense_count = len(record.expense_ids)
    
    def action_view_expenses(self):
        """View CSR expenses for this fund"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'CSR Expenses',
            'res_model': 'truckguard.csr.expense',
            'view_mode': 'list,form',
            'domain': [('csr_fund_id', '=', self.id)],
            'context': {'default_csr_fund_id': self.id},
        }
    
    def action_forecast_impact(self):
        """
        Button action to trigger AI forecast via LM Studio
        Endpoint: http://host.docker.internal:1234/v1/chat/completions
        """
        self.ensure_one()
        
        # Update status
        self.write({
            'forecast_status': 'processing',
        })
        
        try:
            # Prepare historical data prompt
            prompt = self._prepare_forecast_prompt()
            
            # Call LM Studio API
            forecast_result = self._call_lm_studio_api(prompt)
            
            # Store results
            self.write({
                'ai_forecast_result': forecast_result,
                'forecast_date': fields.Datetime.now(),
                'forecast_status': 'completed',
            })
            
            # Show success message
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Forecast Completed',
                    'message': 'AI forecast has been generated successfully.',
                    'type': 'success',
                    'sticky': False,
                }
            }
            
        except Exception as e:
            # Store error
            self.write({
                'ai_forecast_result': f'Error: {str(e)}',
                'forecast_date': fields.Datetime.now(),
                'forecast_status': 'error',
            })
            
            # Show error message
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Forecast Error',
                    'message': f'Failed to generate forecast: {str(e)}',
                    'type': 'danger',
                    'sticky': True,
                }
            }
    
    def _prepare_forecast_prompt(self):
        """
        Prepare structured prompt for LM Studio AI
        NOTE: NO CO₂ emissions data included - only financial/social impacts
        """
        self.ensure_one()
        
        # Get historical data (previous fiscal years)
        historical_records = self.search([
            ('fiscal_year', '<', self.fiscal_year),
            ('state', 'in', ['completed', 'in_progress']),
        ], order='fiscal_year desc', limit=3)
        
        # Build historical context
        historical_data = []
        for record in historical_records:
            historical_data.append({
                'fiscal_year': record.fiscal_year,
                'budget_allocations': {
                    'renewable_energy': record.renewable_energy_budget,
                    'education': record.education_budget,
                    'welfare': record.welfare_budget,
                    'healthcare': record.healthcare_budget,
                    'other': record.other_budget,
                },
                'actual_disbursements': {
                    'renewable_energy': record.renewable_energy_actual,
                    'education': record.education_actual,
                    'welfare': record.welfare_actual,
                    'healthcare': record.healthcare_actual,
                    'other': record.other_actual,
                },
                'impact_ratings': {
                    'renewable_energy': record.renewable_energy_rating or 'N/A',
                    'education': record.education_rating or 'N/A',
                    'welfare': record.welfare_rating or 'N/A',
                    'healthcare': record.healthcare_rating or 'N/A',
                },
                'utilization_rate': f"{record.utilization_rate:.1f}%",
            })
        
        # Current allocation
        current_allocation = {
            'fiscal_year': self.fiscal_year,
            'budget_allocations': {
                'renewable_energy': self.renewable_energy_budget,
                'education': self.education_budget,
                'welfare': self.welfare_budget,
                'healthcare': self.healthcare_budget,
                'other': self.other_budget,
            },
            'total_budget': self.total_budget,
        }
        
        # External factors
        external_factors = {
            'regulatory_changes': self.regulatory_changes or 'None specified',
            'market_conditions': self.market_conditions or 'None specified',
            'other_factors': self.external_factors or 'None specified',
        }
        
        # Build comprehensive prompt
        prompt = f"""You are a Corporate Social Responsibility (CSR) forecasting analyst. Analyze the historical CSR fund allocation data and predict the future impact of the current allocation strategy.

IMPORTANT: Focus ONLY on financial, social, and economic impacts. Do NOT include or reference any CO₂ emissions or environmental operational data.

Historical CSR Data (Past {len(historical_records)} Fiscal Years):
{json.dumps(historical_data, indent=2)}

Current Fiscal Year Allocation ({self.fiscal_year}):
{json.dumps(current_allocation, indent=2)}

External Factors to Consider:
{json.dumps(external_factors, indent=2)}

Please provide a comprehensive forecast analysis covering:

1. FINANCIAL IMPACT PREDICTION
   - Expected utilization rate based on historical trends
   - Budget allocation efficiency for each category
   - ROI predictions for each CSR category

2. SOCIAL & ECONOMIC IMPACT PREDICTION
   - Expected community benefit for each category
   - Long-term social impact based on past performance
   - Economic multiplier effects

3. SUCCESS LIKELIHOOD ASSESSMENT
   - Which categories are most likely to succeed based on historical ratings
   - Risk factors for each category
   - Recommended focus areas

4. BUDGET OPTIMIZATION RECOMMENDATIONS
   - Should any category budget be increased or decreased?
   - Allocation rebalancing suggestions
   - Priority ranking of categories

5. EXTERNAL FACTOR CONSIDERATIONS
   - How regulatory changes might affect outcomes
   - Market condition impacts on CSR effectiveness
   - Mitigation strategies

Please provide actionable insights for CSR fund management decision-making."""

        return prompt
    
    def _call_lm_studio_api(self, prompt):
        """
        Call LM Studio local API endpoint
        Use host.docker.internal to reach host machine from Docker container
        Endpoint: http://host.docker.internal:1234/v1/chat/completions
        """
        # For Docker containers, use host.docker.internal to reach the host machine
        url = "http://host.docker.internal:1234/v1/chat/completions"
        
        payload = {
            "model": "local-model",  # LM Studio uses "local-model" by default
            "messages": [
                {
                    "role": "system",
                    "content": "You are a CSR financial analyst expert. Provide detailed, data-driven forecasts and recommendations."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "max_tokens": 2000,
            "stream": False
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        # Make API request
        response = requests.post(url, json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        
        # Parse response
        result = response.json()
        
        # Extract AI message
        if 'choices' in result and len(result['choices']) > 0:
            ai_response = result['choices'][0]['message']['content']
            return ai_response
        else:
            raise Exception("Invalid response format from LM Studio API")
