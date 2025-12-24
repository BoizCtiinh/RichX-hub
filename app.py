from flask import Flask, request, jsonify
from flask_cors import CORS
import time
import threading
import os

app = Flask(__name__)
CORS(app)

# Lưu trữ data trong memory
data_storage = {
    "rip_indra": [],
    "dough_king": [],
    "soul_reaper": [],
    "dark_beard": []
}

# Lock để thread-safe
storage_lock = threading.Lock()

# Hàm tự động xóa data sau 200s
def auto_cleanup():
    while True:
        time.sleep(10)  # Check mỗi 10 giây
        current_time = time.time()
        
        with storage_lock:
            for boss_type in data_storage:
                data_storage[boss_type] = [
                    item for item in data_storage[boss_type]
                    if current_time - item.get('timestamp', 0) < 200
                ]

# Start cleanup thread
cleanup_thread = threading.Thread(target=auto_cleanup, daemon=True)
cleanup_thread.start()

# Mapping type names
BOSS_TYPES = {
    "rip_indra": "Rip_Indra True Form",
    "dough_king": "Dough King",
    "soul_reaper": "Soul Reaper",
    "dark_beard": "Dark Beard"
}

@app.route('/')
def home():
    return jsonify({
        "message": "Boss Tracker API",
        "endpoints": {
            "POST /api/data": "Submit boss data",
            "GET /api/data/rip_indra": "Get Rip Indra data",
            "GET /api/data/dough_king": "Get Dough King data",
            "GET /api/data/soul_reaper": "Get Soul Reaper data",
            "GET /api/data/dark_beard": "Get Dark Beard data"
        }
    })

@app.route('/api/data', methods=['POST'])
def post_data():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"status": False, "message": "No data provided"}), 400
        
        # Validate required fields
        required_fields = ['Players', 'JobId', 'Type']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    "status": False, 
                    "message": f"Missing required field: {field}"
                }), 400
        
        # Xác định boss type
        boss_type = None
        data_type = data['Type'].lower().replace(" ", "_")
        
        if "rip_indra" in data_type or "rip indra" in data['Type'].lower():
            boss_type = "rip_indra"
        elif "dough_king" in data_type or "dough king" in data['Type'].lower():
            boss_type = "dough_king"
        elif "soul_reaper" in data_type or "soul reaper" in data['Type'].lower():
            boss_type = "soul_reaper"
        elif "dark_beard" in data_type or "darkbeard" in data_type or "dark beard" in data['Type'].lower():
            boss_type = "dark_beard"
        else:
            return jsonify({
                "status": False, 
                "message": "Invalid boss type"
            }), 400
        
        # Thêm timestamp
        data_entry = {
            "Players": data['Players'],
            "JobId": data['JobId'],
            "Type": data['Type'],
            "timestamp": time.time()
        }
        
        with storage_lock:
            data_storage[boss_type].append(data_entry)
        
        return jsonify({
            "status": True,
            "message": "Data added successfully",
            "boss_type": boss_type
        }), 201
        
    except Exception as e:
        return jsonify({
            "status": False,
            "message": str(e)
        }), 500

@app.route('/api/data/<boss_name>', methods=['GET'])
def get_boss_data(boss_name):
    try:
        boss_name = boss_name.lower()
        
        if boss_name not in BOSS_TYPES:
            return jsonify({
                "status": False,
                "message": "Invalid boss name"
            }), 404
        
        current_time = time.time()
        
        with storage_lock:
            # Lọc data còn valid (< 200s)
            valid_data = [
                {
                    "Players": item['Players'],
                    "JobId": item['JobId'],
                    "Type": item['Type']
                }
                for item in data_storage[boss_name]
                if current_time - item['timestamp'] < 200
            ]
            
            # Cập nhật lại storage (xóa data hết hạn)
            data_storage[boss_name] = [
                item for item in data_storage[boss_name]
                if current_time - item['timestamp'] < 200
            ]
        
        return jsonify({
            "status": True,
            "count": len(valid_data),
            "data": valid_data,
            "last_update": current_time
        }), 200
        
    except Exception as e:
        return jsonify({
            "status": False,
            "message": str(e)
        }), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port, debug=False)