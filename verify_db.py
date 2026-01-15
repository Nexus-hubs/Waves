#!/usr/bin/env python3
"""Verify database schema and indexes"""
import sqlite3

conn = sqlite3.connect('wave_forecasts.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("=== Tables ===")
for table in tables:
    print(f"  - {table[0]}")

# Get all indexes
cursor.execute("SELECT name, tbl_name FROM sqlite_master WHERE type='index'")
indexes = cursor.fetchall()
print("\n=== Indexes ===")
for idx in indexes:
    print(f"  - {idx[0]} on table {idx[1]}")

# Get schema for wave_forecasts table
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='wave_forecasts'")
schema = cursor.fetchone()
print("\n=== wave_forecasts Table Schema ===")
print(schema[0])

# Get schema for api_metadata table
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='api_metadata'")
schema = cursor.fetchone()
print("\n=== api_metadata Table Schema ===")
print(schema[0])

conn.close()
print("\n✓ Database verification complete!")
