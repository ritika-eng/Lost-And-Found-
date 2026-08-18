"""
Simple test server - run this first to verify Flask works
"""

from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>CampusFind - Test</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                background: #f5f4f0;
                margin: 0;
            }
            .box {
                background: white;
                padding: 40px;
                border-radius: 16px;
                text-align: center;
                box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            }
            h1 { color: #3C3489; margin: 0 0 10px; }
            p { color: #666; margin: 5px 0; }
            .success { color: #3B6D11; font-weight: bold; font-size: 18px; margin: 20px 0; }
        </style>
    </head>
    <body>
        <div class="box">
            <h1>🔍 CampusFind</h1>
            <div class="success">✅ Flask is working!</div>
            <p>Server is running correctly.</p>
            <p>Now you can run the main app:</p>
            <p style="font-family: monospace; background: #f5f4f0; padding: 10px; margin-top: 10px;">python app.py</p>
        </div>
    </body>
    </html>
    '''

if __name__ == '__main__':
    print("\n🧪 Test server starting...")
    print("📍 Open: http://localhost:5000\n")
    app.run(debug=True, port=5000)
