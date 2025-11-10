# -*- coding: utf-8 -*-

# Core Models
from . import truckguard
from . import truckguard_truck
from . import truckguard_driver
from . import hr_employee
from . import fleet_vehicle
from . import fleet_vehicle_model
from . import truck_inspection
from . import transport_permit
from . import violation_management

# Violations & Reporting (NEW - Integrated from friend's module)
from . import truckguard_route                  # Route model with Haversine distance
from . import truckguard_cargo                  # Cargo model with CO2 factors
from . import distance_helpers                  # Distance calculation utilities
from . import truckguard_violation              # Trip-level violations (different from violation_management)
from . import truckguard_violations_aggregation # Driver risk scoring & aggregation
from . import violations_permit_bridge          # Permit risk assessment bridge

# Attendance & Performance (Drivers & Shifts)
from . import truckguard_attendance             # Daily attendance tracking
from . import truckguard_performance            # Performance reviews

# Calendar Navigation (Transient Models)
from . import truckguard_calendar               # Attendance calendar (months/days)
from . import truckguard_performance_calendar   # Performance calendar (months/weeks)

# Accounting Models
from . import truckguard_driver_expense         # Driver Expense Claims
from . import truckguard_driver_fine            # Driver Fines & Penalties
from . import truckguard_csr_expense            # CSR Expenses
from . import truckguard_csr_fund               # CSR Fund Allocation with AI
