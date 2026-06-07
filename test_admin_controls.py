import sqlite3
import requests
import json

API_BASE = "http://127.0.0.1:5000"

def test_admin_flow():
    print("=== STARTING ADMIN CONTROLS TESTS ===")
    
    # 1. Verify unauthorized access (using dummy non-admin ID)
    dummy_id = 999
    print("\n[Step 1] Verifying 403 unauthorized responses for non-admin user...")
    
    res = requests.get(f"{API_BASE}/api/admin/responders?admin_id={dummy_id}")
    assert res.status_code == 403
    print("GET responders status:", res.status_code)
    
    res = requests.post(f"{API_BASE}/api/admin/responder/update_points", json={
        "admin_id": dummy_id, "responder_id": 26, "points": 100
    })
    assert res.status_code == 403
    print("POST update_points status:", res.status_code)
    
    res = requests.post(f"{API_BASE}/api/admin/responder/delete", json={
        "admin_id": dummy_id, "responder_id": 26
    })
    assert res.status_code == 403
    print("POST delete responder status:", res.status_code)
    
    res = requests.get(f"{API_BASE}/api/admin/sos_history?admin_id={dummy_id}")
    assert res.status_code == 403
    print("GET history status:", res.status_code)
    
    res = requests.post(f"{API_BASE}/api/admin/sos/force_cancel", json={
        "admin_id": dummy_id, "sos_id": 1
    })
    assert res.status_code == 403
    print("POST force cancel status:", res.status_code)

    # Get an actual admin user ID from the database
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    admin_row = cursor.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone()
    assert admin_row, "No admin user found in database. Seed an admin user first."
    admin_id = admin_row[0]
    print(f"\nFound Admin ID: {admin_id}")
    
    # Create a dummy responder to test updates and deletion
    responder_mobile = "0000000000"
    cursor.execute("DELETE FROM users WHERE mobile=?", (responder_mobile,))
    conn.commit()
    conn.close()
    
    # 2. Admin creates a responder
    print("\n[Step 2] Admin creating dummy responder...")
    res = requests.post(f"{API_BASE}/api/admin/create_responder", json={
        "admin_id": admin_id,
        "name": "Test Responder",
        "mobile": responder_mobile,
        "password": "password123",
        "role": "volunteer"
    })
    assert res.status_code == 200
    print("Create responder:", res.json())
    
    # Get the responder's ID
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    resp_row = cursor.execute("SELECT id, trust_points FROM users WHERE mobile=?", (responder_mobile,)).fetchone()
    assert resp_row
    responder_id = resp_row[0]
    initial_points = resp_row[1]
    conn.close()
    print(f"Created Responder ID: {responder_id} | Initial Points: {initial_points}")
    
    # 3. Query all responders
    print("\n[Step 3] Fetching responders list...")
    res = requests.get(f"{API_BASE}/api/admin/responders?admin_id={admin_id}")
    assert res.status_code == 200
    responders = res.json()["responders"]
    found = any(r["id"] == responder_id for r in responders)
    assert found, "Created responder not found in list"
    print(f"Total Responders: {len(responders)}")
    
    # 4. Update responder points
    print("\n[Step 4] Updating responder points to 75...")
    res = requests.post(f"{API_BASE}/api/admin/responder/update_points", json={
        "admin_id": admin_id,
        "responder_id": responder_id,
        "points": 75
    })
    assert res.status_code == 200
    print("Update points response:", res.json())
    
    # Verify in DB
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    updated_points = cursor.execute("SELECT trust_points FROM users WHERE id=?", (responder_id,)).fetchone()[0]
    conn.close()
    assert updated_points == 75
    print(f"Verified Points: {updated_points}")
    
    # 5. Get SOS History
    print("\n[Step 5] Retrieving SOS history logs...")
    res = requests.get(f"{API_BASE}/api/admin/sos_history?admin_id={admin_id}")
    assert res.status_code == 200
    history = res.json()["history"]
    print(f"Total History Records: {len(history)}")
    
    # 6. Delete responder
    print("\n[Step 6] Deleting test responder...")
    res = requests.post(f"{API_BASE}/api/admin/responder/delete", json={
        "admin_id": admin_id,
        "responder_id": responder_id
    })
    assert res.status_code == 200
    print("Delete responder response:", res.json())
    
    # Verify deleted in DB
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    still_exists = cursor.execute("SELECT 1 FROM users WHERE id=?", (responder_id,)).fetchone()
    conn.close()
    assert not still_exists
    print("Verified: Responder deleted successfully")
    
    print("\n[SUCCESS] ALL ADMIN CONTROL API TESTS PASSED!")

if __name__ == "__main__":
    test_admin_flow()
