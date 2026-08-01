from flask import Flask, jsonify, request
from flask_cors import CORS
import sys
import os
from dotenv import load_dotenv
from main import build_wrapped

load_dotenv()

app = Flask(__name__)
CORS(app)

TMDB_API_KEY = os.getenv('TMDB_API_KEY')

if not TMDB_API_KEY:
    print("ERROR: TMDB_API_KEY not found in .env file", file=sys.stderr)
    sys.exit(1)

@app.route('/api/wrapped', methods=['POST'])
def get_wrapped():
    """Generate wrapped.json for a given username (uses shared TMDB API key)."""
    data = request.json
    username = data.get('username', '').strip()

    if not username:
        return jsonify({'error': 'Letterboxd username required'}), 400

    try:
        print(f"Generating wrapped for @{username}...", file=sys.stderr)
        result = build_wrapped(username, TMDB_API_KEY)
        return jsonify(result)
    except Exception as e:
        error_msg = str(e)
        print(f"Error: {error_msg}", file=sys.stderr)
        return jsonify({'error': error_msg}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
