
import sqlite3
import json

def check_audit_deep():
    try:
        conn = sqlite3.connect('db/audit.db')
        cursor = conn.cursor()
        
        # Get all rows from audit_log
        cursor.execute("SELECT * FROM audit_log ORDER BY created_at DESC LIMIT 20")
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        
        print(f"Columns: {columns}")
        print("\nLast 20 Audit Logs:")
        for row in rows:
            record = dict(zip(columns, row))
            print(f"Task ID: {record['task_id']} | Agent: {record['agent']} | Status: {record['status']}")
            print(f"Goal: {record['goal']}")
            # We don't have a 'result' column in the schema we saw earlier... 
            # Wait, let's check the schema again. 
            print("-" * 20)
            
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_audit_deep()
