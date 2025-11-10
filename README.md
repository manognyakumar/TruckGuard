# TruckGuard - Complete Fleet Management System for Odoo 19

## Overview
TruckGuard is a comprehensive fleet management and tracking system designed for Odoo 19. It provides complete tools to manage fleet vehicles, drivers, permits, inspections, violations, performance tracking, attendance, expenses, CSR initiatives, routes, cargo, and advanced reporting with AI-powered analytics.

## Features

### Fleet Vehicle Management
- Complete vehicle profiles with VIN, license plate, make, model, and year
- Odometer tracking and fuel consumption monitoring
- Transport permits with expiry tracking and risk assessment
- Truck inspections with violation management
- Driver assignments and vehicle status tracking
- Integration with Odoo fleet module

### Driver Management
- Detailed driver profiles integrated with HR employees
- License number and expiry tracking
- Driver availability status and performance monitoring
- Driver risk assessment based on violations
- Emergency contact information
- Comprehensive expense and fine tracking
- Smart buttons for quick navigation

### Attendance & Performance Tracking
- Calendar-based attendance tracking for drivers
- Weekly performance monitoring and evaluation
- Performance calendar integration
- Automated employee synchronization from HR module
- Performance metrics and KPI tracking

### Violations Management
- Trip violations tracking (speeding, harsh braking, idling, etc.)
- Inspection violations from truck inspections
- Automated driver risk score calculation
- Violation categories and severity levels
- Daily automated risk recalculation via cron jobs
- Permit risk assessment integration

### Financial Management
- Driver expense tracking with full accounting integration
- Driver fines and penalties management
- CSR (Corporate Social Responsibility) expense tracking
- **CSR Fund Allocation with AI-powered impact forecasting**
- Accounting integration with auto-generated journal entries
- Default accounts for expenses, payables, and CSR initiatives

### Route & Cargo Management
- Route planning and tracking
- Cargo management with weight and volume tracking
- CO2 emissions calculation and monitoring
- Distance-based calculations and analytics
- Sustainability reporting

### Advanced Reporting & Analytics
- **Violations Report Wizard**: Generate detailed violation reports by driver, date range, and severity
- **CO2 Emissions Report Wizard**: Track environmental impact and carbon footprint
- PDF report generation with customizable templates
- Real-time dashboards for violations and driver risk
- Performance analytics and trends

### AI-Powered Features
- **CSR Impact Forecasting**: AI-driven predictions for CSR fund allocation effectiveness
- Automated risk assessment for drivers and permits
- Intelligent violation pattern detection

### Security & Access Control
- **User Role**: Read-only access to trucks and drivers
- **Manager Role**: Full CRUD access to all records
- Record rules for data access control
- Multi-company support

### Integration & Automation
- Mail integration with chatter for communication
- Automated email notifications for permits, inspections, and violations
- Activity management for follow-ups
- Scheduled cron jobs for automated tasks
- Integration with HR, Fleet, Accounting, Stock, and Project modules

## Module Structure
```
truckguard/
├── __init__.py
├── __manifest__.py
├── README.md
├── controllers/
│   ├── __init__.py
│   └── main.py
├── models/
│   ├── __init__.py
│   ├── distance_helpers.py
│   ├── fleet_vehicle.py
│   ├── fleet_vehicle_model.py
│   ├── hr_employee.py
│   ├── transport_permit.py
│   ├── truck_inspection.py
│   ├── truckguard.py
│   ├── truckguard_attendance.py
│   ├── truckguard_calendar.py
│   ├── truckguard_cargo.py
│   ├── truckguard_csr_expense.py
│   ├── truckguard_csr_fund.py
│   ├── truckguard_driver.py
│   ├── truckguard_driver_expense.py
│   ├── truckguard_driver_fine.py
│   ├── truckguard_performance.py
│   ├── truckguard_performance_calendar.py
│   ├── truckguard_route.py
│   ├── truckguard_truck.py
│   ├── truckguard_violation.py
│   ├── truckguard_violations_aggregation.py
│   ├── violation_management.py
│   └── violations_permit_bridge.py
├── views/
│   ├── fleet_vehicle_views.xml
│   ├── hr_employee_views.xml
│   ├── reports_views.xml
│   ├── transport_permit_views.xml
│   ├── truck_inspection_views.xml
│   ├── truckguard_attendance_views.xml
│   ├── truckguard_calendar_views.xml
│   ├── truckguard_csr_expense_views.xml
│   ├── truckguard_csr_fund_views.xml
│   ├── truckguard_driver_expense_views.xml
│   ├── truckguard_driver_fine_views.xml
│   ├── truckguard_menu.xml
│   ├── truckguard_performance_calendar_views.xml
│   ├── truckguard_performance_views.xml
│   ├── truckguard_routes_cargo_views.xml
│   ├── truckguard_views.xml
│   ├── truckguard_violation_views.xml
│   ├── violation_management_views.xml
│   └── violations_aggregation_views.xml
├── wizards/
│   ├── __init__.py
│   ├── co2_report_wizard.py
│   └── violation_report_wizard.py
├── reports/
│   └── report_templates.xml
├── security/
│   ├── truckguard_security.xml
│   └── ir.model.access.csv
├── data/
│   ├── account_accounts.xml
│   ├── account_journal.xml
│   ├── accounting_sequences.xml
│   ├── inspection_sequence.xml
│   ├── ir_cron.xml
│   ├── mail_template.xml
│   ├── permit_mail_template.xml
│   ├── permit_sequence.xml
│   ├── product_data.xml
│   ├── violation_categories.xml
│   ├── violation_sequence.xml
│   └── violations_cron.xml
└── static/
    ├── description/
    │   └── index.html
    └── src/
        ├── css/
        │   ├── truckguard.css
        │   └── truckguard_frontend.css
        └── js/
            ├── truckguard.js
            └── truckguard_frontend.js
```

## Installation

1. Copy the `truckguard` folder to your Odoo addons directory
2. Restart the Odoo server
3. Update the Apps list (Apps → Update Apps List)
4. Search for "TruckGuard" in the Apps menu
5. Click Install

## Configuration

### Initial Setup
1. Navigate to TruckGuard from the main menu
2. Go to Configuration (requires Manager role)
3. Set up your first trucks and drivers

### User Permissions
- Assign users to either "TruckGuard User" or "TruckGuard Manager" groups
- Users: Can view trucks and drivers
- Managers: Can create, edit, and delete all records

## Usage

### Creating a Fleet Vehicle
1. Go to TruckGuard → Fleet → Vehicles
2. Click "Create"
3. Fill in the vehicle details:
   - License Plate and VIN (required)
   - Make, Model, Year
   - Driver assignment
   - Odometer reading
4. Save the record

### Managing Transport Permits
1. Go to TruckGuard → Permits → Transport Permits
2. Click "Create"
3. Fill in permit details:
   - Vehicle and permit number
   - Issue and expiry dates
   - Issuing authority
4. System automatically calculates risk score based on driver violations

### Recording Truck Inspections
1. Go to TruckGuard → Inspections → Truck Inspections
2. Click "Create"
3. Select vehicle and inspector
4. Record inspection findings and violations
5. System auto-generates violation records

### Tracking Driver Performance
1. Go to TruckGuard → Drivers → Performance
2. View weekly performance records
3. Monitor attendance through calendar view
4. Track KPIs and performance metrics

### Managing Violations
1. **Trip Violations**: Go to TruckGuard → Violations → Trip Violations
   - Record speeding, harsh braking, idling incidents
   - System auto-calculates driver risk scores
2. **Driver Risk Dashboard**: View aggregated risk scores and violation history
3. Daily automated risk recalculation via scheduled cron job

### Recording Expenses
1. **Driver Expenses**: Go to TruckGuard → Accounting → Driver Expenses
   - Record fuel, maintenance, and other expenses
   - Auto-generates accounting journal entries
2. **Driver Fines**: Track penalties and violations
3. **CSR Expenses**: Manage corporate social responsibility spending
4. **CSR Fund Allocation**: Use AI-powered forecasting for impact prediction

### Route & Cargo Management
1. Go to TruckGuard → Operations → Routes
2. Create routes with origin, destination, and distance
3. Link cargo with weight and volume
4. Track CO2 emissions automatically

### Generating Reports
1. **Violations Report**:
   - Go to TruckGuard → Reports → Violations Report
   - Select date range, driver, and severity
   - Generate PDF or view online
2. **CO2 Emissions Report**:
   - Go to TruckGuard → Reports → CO2 Report
   - Select routes and date range
   - Analyze environmental impact

## Technical Details

### Models
**Core Models:**
- `fleet.vehicle`: Extended fleet vehicle management
- `fleet.vehicle.model`: Fleet vehicle model integration
- `truckguard.truck`: Legacy truck model
- `truckguard.driver`: Driver management
- `hr.employee`: Extended HR employee for drivers

**Permits & Inspections:**
- `transport.permit`: Transport permit management
- `truck.inspection`: Truck inspection records
- `violation.management`: Inspection violation tracking
- `violations.permit.bridge`: Links violations to permits

**Violations & Risk:**
- `truckguard.violation`: Trip violation records
- `truckguard.violations.aggregation`: Driver risk scores and analytics

**Attendance & Performance:**
- `truckguard.attendance`: Driver attendance records
- `truckguard.calendar`: Calendar-based attendance
- `truckguard.performance`: Weekly performance tracking
- `truckguard.performance.calendar`: Performance calendar view

**Financial Models:**
- `truckguard.driver.expense`: Driver expense tracking
- `truckguard.driver.fine`: Driver fines and penalties
- `truckguard.csr.expense`: CSR expense management
- `truckguard.csr.fund`: CSR fund allocation with AI forecasting

**Operations:**
- `truckguard.route`: Route planning and tracking
- `truckguard.cargo`: Cargo management
- `distance.helpers`: Distance calculation utilities

**Wizards:**
- `violation.report.wizard`: Generate violation reports
- `co2.report.wizard`: Generate CO2 emissions reports

### Dependencies
- `base`: Core Odoo module
- `web`: Web interface
- `mail`: Chatter and activity features
- `hr`: Human Resources
- `hr_attendance`: Attendance tracking
- `hr_timesheet`: Timesheet management
- `fleet`: Fleet management
- `stock`: Inventory and logistics
- `project`: Project management
- `account`: Accounting and finance

### Database Tables
**Core:**
- `fleet_vehicle` (extended)
- `truckguard_truck`
- `truckguard_driver`
- `hr_employee` (extended)

**Permits & Inspections:**
- `transport_permit`
- `truck_inspection`
- `violation_management`
- `violations_permit_bridge`

**Violations:**
- `truckguard_violation`
- `truckguard_violations_aggregation`

**Attendance & Performance:**
- `truckguard_attendance`
- `truckguard_calendar`
- `truckguard_performance`
- `truckguard_performance_calendar`

**Financial:**
- `truckguard_driver_expense`
- `truckguard_driver_fine`
- `truckguard_csr_expense`
- `truckguard_csr_fund`

**Operations:**
- `truckguard_route`
- `truckguard_cargo`

### Automated Jobs (Cron)
- Daily driver risk score recalculation
- Automated employee synchronization
- Permit expiry notifications
- Inspection reminders

## Extending the Module

### Adding New Fields
Edit the model files in the `models/` directory and update corresponding views in `views/`.

### Custom Controllers
Add new routes in `controllers/main.py` for web interfaces.

### Additional Security
Modify `security/truckguard_security.xml` to add custom rules and update `security/ir.model.access.csv` for model access rights.

### Creating New Reports
1. Add wizard in `wizards/` directory
2. Create report template in `reports/report_templates.xml`
3. Add view in `views/reports_views.xml`

### Adding Automated Jobs
Add cron job definitions in `data/ir_cron.xml` or create new XML files in `data/` directory.

## Key Features in Detail

### AI-Powered CSR Fund Allocation
- Machine learning-based impact forecasting
- Predictive analytics for CSR investment effectiveness
- Data-driven decision support for sustainability initiatives
- ROI prediction for social responsibility programs

### Comprehensive Violation System
- **Trip Violations**: Real-time tracking of driving behavior
  - Speeding incidents
  - Harsh braking events
  - Excessive idling
  - Unauthorized stops
- **Inspection Violations**: Systematic recording of vehicle defects
- **Risk Scoring**: Automated calculation of driver risk levels
- **Integration**: Violations impact permit approvals and renewals

### Advanced Reporting
- **Violations Dashboard**: Real-time visualization of safety metrics
- **CO2 Tracking**: Environmental impact monitoring
- **Custom Reports**: Flexible reporting with date ranges and filters
- **PDF Export**: Professional report generation
- **Analytics**: Trend analysis and performance insights

### Accounting Integration
- Automatic journal entry generation for expenses
- Configurable default accounts and journals
- Multi-currency support
- Cost center tracking
- Budget management for CSR initiatives

## Support & Contribution
For issues, questions, or contributions, please contact your Odoo administrator or development team.

## License
This module is licensed under LGPL-3.

## Credits
- **Author**: Your Company
- **Version**: 19.0.1.6.0
- **Compatibility**: Odoo 19.0
- **Category**: Services
- **License**: LGPL-3

## Changelog

### Version 19.0.1.6.0 (2025-11-10)
- Added CSR Fund Allocation with AI-powered impact forecasting
- Enhanced sustainability tracking and reporting
- Integrated machine learning for predictive analytics

### Version 19.0.1.5.0
- Comprehensive violations tracking system
- Driver risk assessment and scoring
- Violations and CO2 emissions reporting wizards
- Route and cargo management with environmental impact tracking
- Daily automated risk recalculation via cron jobs

### Version 19.0.1.4.0
- Added driver expense management with accounting integration
- Implemented driver fines and penalties tracking
- CSR expense management module
- Full accounting integration with auto-generated journal entries

### Version 19.0.1.3.0
- Performance tracking and calendar integration
- Weekly driver performance monitoring
- Attendance management system
- Performance KPIs and analytics

### Version 19.0.1.2.0
- Transport permit management with risk assessment
- Truck inspection module with violation tracking
- Automated employee synchronization from HR
- Email notification system

### Version 19.0.1.1.0
- Fleet vehicle integration
- Enhanced driver management with HR integration
- Advanced security and access control

### Version 19.0.1.0.0 (Initial Release)
- Basic truck and driver management
- Security groups and access rules
- Mail integration
