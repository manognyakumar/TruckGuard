# -*- coding: utf-8 -*-

from . import models
from . import wizards  # NEW: Import wizards for violations & CO2 reporting


def post_init_hook(env):
    """
    This hook handles database migration tasks:
    1. Renames truck_id to vehicle_id in truckguard.truck.inspection table
    2. Renames inspection_date to inspection_datetime
    3. Archives all pre-existing fleet vehicles for a fresh start
    """
    cr = env.cr
    
    # Check if the table exists and has the old column truck_id
    cr.execute("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name='truckguard_truck_inspection' 
        AND column_name='truck_id'
    """)
    
    if cr.fetchone():
        # Rename the column
        cr.execute("""
            ALTER TABLE truckguard_truck_inspection 
            RENAME COLUMN truck_id TO vehicle_id
        """)
        env.cr.commit()
        print("✓ Renamed truck_id to vehicle_id in truckguard_truck_inspection table")
    
    # Check if the table has the old inspection_date column
    cr.execute("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name='truckguard_truck_inspection' 
        AND column_name='inspection_date'
    """)
    
    if cr.fetchone():
        # Rename the column
        cr.execute("""
            ALTER TABLE truckguard_truck_inspection 
            RENAME COLUMN inspection_date TO inspection_datetime
        """)
        env.cr.commit()
        print("✓ Renamed inspection_date to inspection_datetime in truckguard_truck_inspection table")
    
    # Archive all existing fleet vehicles for a fresh start
    # This allows you to start with only trucks you'll actually inspect
    fleet_vehicles = env['fleet.vehicle'].search([('active', '=', True)])
    if fleet_vehicles:
        fleet_vehicles.write({'active': False})
        print(f"✓ Archived {len(fleet_vehicles)} pre-existing fleet vehicles for fresh start")


