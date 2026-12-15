
from sources import fetch_all_sources
from lead_engine import save_leads, initialize_database

initialize_database()

print("Starting daily lead collection...")

leads = fetch_all_sources()

if leads.empty:
    print("No new data returned from connected sources.")
else:
    count = save_leads(leads)
    print(f"Processed {count} lead records.")

print("Daily collection finished.")
