from flask import Flask, request, jsonify
from actions import (
    open_youtube, web_search, send_email, close_tab, go_back,
    scroll_down, close_window, increase_volume, decrease_volume
)

app = Flask(__name__)

@app.route('/open_youtube', methods=['POST'])
def handle_open_youtube():
    data = request.json or {}
    query = data.get('query')
    if query:
        open_youtube(query)
        return jsonify({"status": "success"}), 200
    return jsonify({"status": "error", "message": "Missing 'query' parameter"}), 400

@app.route('/web_search', methods=['POST'])
def handle_web_search():
    data = request.json or {}
    query = data.get('query')
    if query:
        web_search(query)
        return jsonify({"status": "success"}), 200
    return jsonify({"status": "error", "message": "Missing 'query' parameter"}), 400

@app.route('/send_email', methods=['POST'])
def handle_send_email():
    data = request.json or {}
    to_address = data.get('to')
    subject = data.get('subject', 'Message from VoiceAxis')
    body = data.get('body')
    
    if to_address and body:
        send_email(to_address, subject, body)
        return jsonify({"status": "success"}), 200
    return jsonify({"status": "error", "message": "Missing 'to' or 'body' parameter"}), 400

@app.route('/close_tab', methods=['POST'])
def handle_close_tab():
    close_tab()
    return jsonify({"status": "success"}), 200

@app.route('/go_back', methods=['POST'])
def handle_go_back():
    go_back()
    return jsonify({"status": "success"}), 200

@app.route('/scroll_down', methods=['POST'])
def handle_scroll_down():
    scroll_down()
    return jsonify({"status": "success"}), 200

@app.route('/close_window', methods=['POST'])
def handle_close_window():
    close_window()
    return jsonify({"status": "success"}), 200

@app.route('/increase_volume', methods=['POST'])
def handle_increase_volume():
    increase_volume()
    return jsonify({"status": "success"}), 200

@app.route('/decrease_volume', methods=['POST'])
def handle_decrease_volume():
    decrease_volume()
    return jsonify({"status": "success"}), 200

if __name__ == '__main__':
    # Run the Flask server on port 5000
    print("[VoiceAxis Server] Starting HTTP API on port 5000...")
    app.run(host='0.0.0.0', port=5000)
