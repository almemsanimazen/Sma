import time
import threading
import urllib.request
import json
from flask import Flask, render_template_string

app = Flask(__name__)

ROUTER_IP = "172.16.0.1"
API_USER = "api-admin"
API_PASS = "Starlink@2026"

status_data = {
    "traffic": [],
    "total_download": 0.0,
    "total_upload": 0.0,
    "last_update": "جاري التحديث..."
}

def fetch_interfaces_traffic():
    traffic_list = []
    total_rx = 0.0
    total_tx = 0.0
    
    for i in range(1, 8):
        traffic_list.append({
            "id": f"ether{i}",
            "label": f"ستارلينك {i}",
            "rx": 0.0,
            "tx": 0.0,
            "running": False,
            "is_out": False
        })
    
    traffic_list.append({
        "id": "ether8",
        "label": "خروج المشتركين",
        "rx": 0.0,
        "tx": 0.0,
        "running": True,
        "is_out": True
    })

    try:
        url = f"http://{ROUTER_IP}/rest/interface"
        password_mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        password_mgr.add_password(None, url, API_USER, API_PASS)
        handler = urllib.request.HTTPBasicAuthHandler(password_mgr)
        opener = urllib.request.build_opener(handler)
        
        with opener.open(url, timeout=2) as response:
            if response.status == 200:
                interfaces = json.loads(response.read().decode('utf-8'))
                for iface in interfaces:
                    name = iface.get("name", "")
                    running = iface.get("running", False)
                    rx_bytes = int(iface.get("rx-byte", 0))
                    tx_bytes = int(iface.get("tx-byte", 0))
                    
                    rx_mbps = round(rx_bytes / 1024 / 1024 * 8 / 3, 2)
                    tx_mbps = round(tx_bytes / 1024 / 1024 * 8 / 3, 2)
                    
                    total_rx += rx_mbps
                    total_tx += tx_mbps
                    
                    for item in traffic_list:
                        if item["id"].lower() == name.lower():
                            item["running"] = running
                            item["rx"] = rx_mbps
                            item["tx"] = tx_mbps
    except Exception as e:
        print(f"API Connection Error: {e}")

    return traffic_list, round(total_rx, 2), round(total_tx, 2)

def background_worker():
    global status_data
    while True:
        traffic_list, t_rx, t_tx = fetch_interfaces_traffic()
        status_data["traffic"] = traffic_list
        status_data["total_download"] = t_rx
        status_data["total_upload"] = t_tx
        status_data["last_update"] = time.strftime("%H:%M:%S")
        time.sleep(3)

@app.route("/")
def index():
    html = """
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <title>لوحة مراقبة السرعة - Starlink Balancer</title>
        <meta http-equiv="refresh" content="3">
        <style>
            body { font-family: Tahoma, Arial, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 15px; }
            .container { max-width: 600px; margin: auto; }
            .header { background: #1e293b; padding: 15px; border-radius: 16px; text-align: center; margin-bottom: 20px; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }
            h1 { margin: 0 0 5px 0; color: #38bdf8; font-size: 20px; }
            .sub-badge { color: #94a3b8; font-size: 12px; }
            
            /* تصميم بطاقات التحميل والتنزيل مثل Speedtest */
            .speed-cards { display: flex; gap: 15px; margin-bottom: 20px; }
            .card { flex: 1; background: #1e293b; padding: 15px; border-radius: 14px; text-align: center; border: 1px solid #334155; box-shadow: 0 4px 6px rgba(0,0,0,0.2); }
            .card h3 { margin: 0 0 10px 0; color: #94a3b8; font-size: 13px; display: flex; align-items: center; justify-content: center; gap: 5px; }
            .card .val { font-size: 22px; font-weight: bold; }
            .dl-val { color: #4ade80; }
            .ul-val { color: #facc15; }

            /* العداد الدائري الجمالي */
            .gauge-container { background: #1e293b; padding: 25px; border-radius: 20px; text-align: center; margin-bottom: 20px; border: 1px solid #334155; position: relative; }
            .gauge-circle { width: 180px; height: 180px; border-radius: 50%; border: 8px solid #334155; border-top-color: #38bdf8; border-right-color: #4ade80; margin: auto; display: flex; flex-direction: column; align-items: center; justify-content: center; animation: pulse 2s infinite; }
            @keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(56, 189, 248, 0.4); } 70% { box-shadow: 0 0 0 15px rgba(56, 189, 248, 0); } 100% { box-shadow: 0 0 0 0 rgba(56, 189, 248, 0); } }
            .gauge-value { font-size: 28px; font-weight: bold; color: #fff; }
            .gauge-unit { font-size: 14px; color: #38bdf8; margin-top: 5px; }

            /* جدول المنافذ */
            table { width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 14px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.2); }
            th, td { padding: 12px; text-align: center; border-bottom: 1px solid #334155; font-size: 13px; }
            th { background: #0f172a; color: #94a3b8; }
            .rx { color: #4ade80; font-weight: bold; }
            .tx { color: #facc15; font-weight: bold; }
            .out-row { background: #1e3a8a; }
            .dot { height: 8px; width: 8px; border-radius: 50%; display: inline-block; margin-left: 5px; }
            .dot-on { background-color: #4ade80; box-shadow: 0 0 8px #4ade80; }
            .dot-off { background-color: #ef4444; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>مراقبة السعات والدمج الذكي</h1>
                <div class="sub-badge">آخر تحديث: {{ status.last_update }}</div>
            </div>

            <!-- بطاقات الرفع والتنزيل العلوية -->
            <div class="speed-cards">
                <div class="card">
                    <h3>⬇ تنزيل (Download)</h3>
                    <div class="val dl-val">{{ status.total_download }}</div>
                    <div style="font-size: 11px; color: #64748b; margin-top: 2px;">Mbps</div>
                </div>
                <div class="card">
                    <h3>⬆ رفع (Upload)</h3>
                    <div class="val ul-val">{{ status.total_upload }}</div>
                    <div style="font-size: 11px; color: #64748b; margin-top: 2px;">Mbps</div>
                </div>
            </div>

            <!-- العداد الدائري المميز -->
            <div class="gauge-container">
                <div class="gauge-circle">
                    <div class="gauge-value">{{ status.total_download }}</div>
                    <div class="gauge-unit">Mbps إجمالي السرعة</div>
                </div>
            </div>

            <!-- جدول تفاصيل المنافذ -->
            <table>
                <thead>
                    <tr>
                        <th>المنفذ</th>
                        <th>الحالة</th>
                        <th>التحميل</th>
                        <th>الرفع</th>
                    </tr>
                </thead>
                <tbody>
                    {% for item in status.traffic %}
                    <tr class="{{ 'out-row' if item.is_out else '' }}">
                        <td style="text-align: right; font-weight: bold;">
                            <span class="dot {{ 'dot-on' if item.running else 'dot-off' }}"></span>
                            {{ item.label }}
                        </td>
                        <td>{{ 'متصل' if item.running else 'غير متصل' }}</td>
                        <td class="rx">{{ item.rx }} Mbps</td>
                        <td class="tx">{{ item.tx }} Mbps</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """
    return render_template_string(html, status=status_data)

if __name__ == "__main__":
    t = threading.Thread(target=background_worker, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=8080)
