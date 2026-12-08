import sqlite3
import os

db_path = os.path.join("instance", "smartwedding.db")
if not os.path.exists(db_path):
    print("Database path not found!")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get existing columns
cursor.execute("PRAGMA table_info(booking)")
columns = [col[1] for col in cursor.fetchall()]

if "function_type" not in columns:
    print("Adding function_type to booking table...")
    cursor.execute("ALTER TABLE booking ADD COLUMN function_type VARCHAR(100)")
else:
    print("function_type already exists.")

if "host_names" not in columns:
    print("Adding host_names to booking table...")
    cursor.execute("ALTER TABLE booking ADD COLUMN host_names VARCHAR(200)")
else:
    print("host_names already exists.")

conn.commit()
conn.close()
print("Migration completed successfully.")
