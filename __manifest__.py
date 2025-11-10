# -*- coding: utf-8 -*-
{
    'name': 'TruckGuard',
    'version': '19.0.1.6.0',  # Incremented for CSR Fund & Sustainability integration
    'category': 'Services',
    'summary': 'Complete Fleet Management with Driver Attendance, Performance, Violations, Reporting & CSR with AI',
    'description': """
        TruckGuard - Complete Fleet Management System
        ============================================
        
        Features:
        * Fleet vehicle management with permits and inspections
        * Driver management with attendance & performance tracking
        * Calendar-based attendance tracking
        * Weekly performance monitoring
        * Driver expenses with full accounting integration
        * Driver fines & penalties tracking
        * CSR expense management
        * CSR Fund Allocation with AI-powered impact forecasting (NEW!)
        * Violations tracking & driver risk assessment
        * Route & Cargo management with CO2 tracking
        * Violations & CO2 emissions reporting
        * Permit risk assessment integration
        * Email notifications
        * Automated employee synchronization
    """,
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'hr', 'hr_attendance', 'hr_timesheet', 'fleet', 'stock', 'project', 'account'],
    'data': [
        # Security (FIRST)
        'security/truckguard_security.xml',
        'security/ir.model.access.csv',  # Merged with friend's access rules
        
        # Sequences (SECOND)
        'data/inspection_sequence.xml',
        'data/permit_sequence.xml',
        'data/accounting_sequences.xml',
        'data/violation_sequence.xml',
        'data/violation_categories.xml',
        'data/product_data.xml',
        
        # Accounting Accounts (THIRD)
        'data/account_accounts.xml',  # Default accounts for expenses/payables
        'data/account_journal.xml',    # Default journal for TruckGuard transactions
        
        # Cron Jobs (FOURTH)
        'data/ir_cron.xml',
        'data/violations_cron.xml',  # NEW: Daily driver risk recalculation
        
        # Core Views (order matters!)
        'views/fleet_vehicle_views.xml',
        'views/truckguard_views.xml',
        
        # NEW: Violations & Reporting Views (load before permit views)
        'views/truckguard_violation_views.xml',       # NEW: Trip violations UI
        'views/violations_aggregation_views.xml',     # NEW: Driver risk dashboard
        
        # Inspection Violations (existing)
        'views/violation_management_views.xml',
        'views/truck_inspection_views.xml',
        
        # Permits (will use risk_score from violations module)
        'views/transport_permit_views.xml',
        
        # Attendance, Performance, Accounting
        'views/truckguard_attendance_views.xml',
        'views/truckguard_performance_views.xml',
        'views/truckguard_calendar_views.xml',
        'views/truckguard_performance_calendar_views.xml',
        'views/truckguard_driver_expense_views.xml',
        'views/truckguard_driver_fine_views.xml',
        'views/truckguard_csr_expense_views.xml',
        'views/truckguard_csr_fund_views.xml',  # NEW: CSR Fund Allocation with AI
        'views/hr_employee_views.xml',
        
        # Routes & Cargo (NEW)
        'views/truckguard_routes_cargo_views.xml',  # NEW: Routes & Cargo management UI
        
        # NEW: Report Wizards
        'views/reports_views.xml',  # NEW: Violations & CO2 report wizards
        
        # Menu (LAST - references all actions above)
        'views/truckguard_menu.xml',
        
        # NEW: Report Templates
        'reports/report_templates.xml',  # NEW: PDF report templates
        
        # Mail Templates (LAST)
        'data/mail_template.xml',
        'data/permit_mail_template.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'post_init_hook': 'post_init_hook',
}
