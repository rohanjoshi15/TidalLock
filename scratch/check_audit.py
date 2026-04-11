
import sqlite3
import json

def check_audit():
    try:
        conn = sqlite3.connect('db/audit.db')
        cursor = conn.cursor()
        
        # Check tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(f"Tables: {tables}")
        
        if ('audit_log',) in tables:
            # Query the last few tasks
            cursor.execute("SELECT id, agent_name, goal, status, result, timestamp FROM audit_log ORDER BY timestamp DESC LIMIT 10")
            rows = cursor.fetchall()
            print("\nLast 10 Audit Logs:")
            for row in rows:
                print(f"ID: {row[0]} | Agent: {row[1]} | Status: {row[3]}")
                print(f"Goal: {row[2]}")
                print(f"Result: {row[4][:200]}..." if row[4] else "Result: None")
                print("-" * 20)
        else:
            print("Table 'audit_log' not found.")
            
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_audit()
