"""
CampusFind - Database User Management
Run this to add or reset user accounts
"""

import sqlite3
import hashlib

DB_PATH = 'campusfind.db'

def add_user(name, email, password, role='student', department=''):
    """Add a new user to the database"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Hash the password
    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    
    try:
        # Try to insert new user
        c.execute(
            "INSERT INTO users(name, email, password, role, department) VALUES(?,?,?,?,?)",
            (name, email, pw_hash, role, department)
        )
        conn.commit()
        print(f"✅ User '{name}' ({email}) added successfully!")
        print(f"   Login with: {email} / {password}")
    except sqlite3.IntegrityError:
        # Email already exists, update instead
        c.execute(
            "UPDATE users SET name=?, password=?, role=?, department=? WHERE email=?",
            (name, pw_hash, role, department, email)
        )
        conn.commit()
        print(f"✅ User '{email}' updated successfully!")
        print(f"   Login with: {email} / {password}")
    
    conn.close()

def list_users():
    """List all users in the database"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    users = c.execute("SELECT id, name, email, role, department FROM users").fetchall()
    
    print("\n📋 All registered users:")
    print("-" * 80)
    for u in users:
        print(f"ID: {u[0]} | {u[1]} | {u[2]} | {u[3]} | {u[4] or 'N/A'}")
    print("-" * 80)
    
    conn.close()

def reset_password(email, new_password):
    """Reset password for an existing user"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    pw_hash = hashlib.sha256(new_password.encode()).hexdigest()
    c.execute("UPDATE users SET password=? WHERE email=?", (pw_hash, email))
    
    if c.rowcount > 0:
        conn.commit()
        print(f"✅ Password reset for {email}")
        print(f"   New login: {email} / {new_password}")
    else:
        print(f"❌ User {email} not found!")
    
    conn.close()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN MENU
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == '__main__':
    print("\n" + "="*60)
    print("       CampusFind - User Management")
    print("="*60)
    
    while True:
        print("\nWhat would you like to do?")
        print("1. Add/Update a user")
        print("2. List all users")
        print("3. Reset password")
        print("4. Quick add: Akash Gupta")
        print("5. Exit")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == '1':
            name = input("Full name: ").strip()
            email = input("Email: ").strip()
            password = input("Password: ").strip()
            role = input("Role (student/admin) [student]: ").strip() or 'student'
            department = input("Department: ").strip()
            add_user(name, email, password, role, department)
        
        elif choice == '2':
            list_users()
        
        elif choice == '3':
            email = input("Email: ").strip()
            password = input("New password: ").strip()
            reset_password(email, password)
        
        elif choice == '4':
            # Quick add for Akash Gupta
            add_user(
                name="Akash Gupta",
                email="akash@campus.edu",
                password="akash123",
                role="student",
                department="CSE Dept."
            )
            print("\n🎯 You can now login with:")
            print("   Email: akash@campus.edu")
            print("   Password: akash123")
        
        elif choice == '5':
            print("\n👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid choice!")
