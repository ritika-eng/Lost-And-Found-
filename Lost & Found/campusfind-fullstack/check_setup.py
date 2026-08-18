"""
CampusFind - Troubleshooting Script
Run this to diagnose issues
"""

import os
import sys

print("\n" + "="*60)
print("  CampusFind Troubleshooting")
print("="*60 + "\n")

# Check 1: Python version
print("✓ Checking Python version...")
print(f"  Python {sys.version}")

# Check 2: Required files exist
print("\n✓ Checking project files...")
files = [
    'app.py',
    'templates/index.html',
    'static/css/style.css',
    'static/js/app.js'
]
for f in files:
    exists = os.path.exists(f)
    status = "✅" if exists else "❌"
    print(f"  {status} {f}")

# Check 3: Flask installed
print("\n✓ Checking Flask installation...")
try:
    import flask
    print(f"  ✅ Flask {flask.__version__} installed")
except ImportError:
    print("  ❌ Flask NOT installed!")
    print("  Run: pip install flask")

# Check 4: PyJWT installed
print("\n✓ Checking PyJWT installation...")
try:
    import jwt
    print(f"  ✅ PyJWT installed")
except ImportError:
    print("  ❌ PyJWT NOT installed!")
    print("  Run: pip install pyjwt")

print("\n" + "="*60)
print("\nIf all checks pass, run the server with:")
print("  python app.py")
print("\nThen open in browser:")
print("  http://localhost:5000")
print("="*60 + "\n")
