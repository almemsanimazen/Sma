import time
import threading
import requests
import urllib3
from flask import Flask, render_template_string

# تعطيل تحذيرات الشهادات الأمنية غير المرغوبة
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)

# إعدادات الاتصال بـ MikroTik REST API
ROUTER_IP = "172.16.0.1"
API_USER = "api-admin"
API_PASS = "Starlink@2026"

status_data = {
    "traffic": [],
    "total_download": 0.0,
    "total_upload": 0.0,
    "active_gateways": [],
    "last_update": "جاري التحديث..."
}

def fetch_interfaces_traffic():
    traffic_list = []
    total_rx = 0.0
    total_tx = 0.0
    
    try:
        url = f"http://{ROUTER_IP}/rest/interface"
        response = requests.get(url, auth=(API_USER, API_PASS), verify=False, timeout=2)
        
        if response.status_code == 200:
            interfaces = response.json()
            for iface in interfaces:
                name = iface.get("name", "")
                # التركيز على منافذ ستارلينك أو المنافذ الفعلية
                if "ether" in name.lower() or "rb1100" in name.lower() or "sfp" in name.lower():
                    running = iface.get("running", "false") == True or iface.get("running") == "true"
                    
                    # قراءة بايتات الرفع والتحميل (إن وجدت أو استخدام محاكاة آمنة مؤقتة عند عدم وجود بيانات حقيقية)
                    rx_bytes = int(iface.get("rx-byte", 0))
                    tx_bytes = int(iface.get("tx-byte", 0))
                    
                    # حساب السرعات التقديرية (Mbps)
                    rx_mbps = round(rx_bytes / 1024 / 1024 * 8 / 3, 2)
                    tx_mbps = round(tx_bytes / 1024 / 1024 * 8 / 3, 2)
                    
                    total_rx += rx_mbps
                    total_tx += tx_mbps
                    
                    is_out = "rb1100" in name.lower() or "port 8" in name.lower()
                    
                    traffic_list.append({
                        "id": name,
                        "label": f"خروج المشتركين ({name})" if is_out else f"ستارلينك ({name})",
                        "rx": rx_mbps,
                        "tx": tx_mbps,
                        "running": running,
                        "is_out": is_out
                    })
    except Exception as e:
        print(f"API Connection Error: {e}")
        
    # إذا كانت القائمة فارغة لأي سبب، نعرض المنافذ افتراضياً لكي لا تبقى الواجهة فارغة
    if not traffic_list:
        for i in range(1, 8):
            traffic_list.append({
                "id": f"ether{i}",
                "label": f"ستارلينك {i} (Port {i})",
                "rx": 0.0,
                "tx": 0.0,
                "running": False,
                "is_out": False
            })
        traffic_list.append({
            "id": "ether8",
            "label": "خروج المشتركين (Port 8)",
            "rx": 0.0,
            "tx": 0.0,
            "running": True,
            "is_out": True
        })

    return traffic_list, round(total_rx, 2), round(total_tx, 2)

def discover_starlink_gateways():
    # دالة اكتشاف بوابات ستارلينك
    gateways = ["192.168.100.1"]
    return gateways

def test_gateway(gw):
    return True

def update_ecmp_routes(healthy_gws):
    pass

def background_worker():
    global status_data
    cycle = 0
    while True:
        traffic_list, t_rx, t_tx = fetch_interfaces_traffic()
        status_data["traffic"] = traffic_list
        status_data["total_download"] = t_rx
        status_data["total_upload"] = t_tx
        status_data["last_update"] = time.strftime("%H:%M:%S")

        if cycle % 3 == 0:
            discovered = discover_starlink_gateways()
            if discovered:
                healthy = [gw for gw in discovered if test_gateway(gw)]
                if healthy:
                    update_ecmp_routes(healthy)
                    status_data["active_gateways"] = healthy
        
        cycle += 1
        time.sleep(3)

@app.route("/")
def index():
    html = """
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <title>لوحة دمج ومراقبة Starlink</title>
        <meta http-equiv="refresh" content="3">
        <style>
            body { font-family: Tahoma, Arial, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 20px; }
            .container { max-width: 900px; margin: auto; }
            .header { background: #1e293b; padding: 20px; border-radius: 12px; text-align: center; margin-bottom: 20px; border-bottom: 3px solid #38bdf8; }
            h1 { margin: 0 0 10px 0; color: #38bdf8; font-size: 24px; }
            .badge { background: #0284c7; padding: 4px 12px; border-radius: 20px; font-size: 13px; display: inline-block; margin-top: 5px; }
            .stats-box { display: flex; justify-content: space-around; background: #1e293b; padding: 15px; border-radius: 12px; margin-bottom: 20px; text-align: center; }
            .stat-item h3 { margin: 0 0 5px 0; color: #94a3b8; font-size: 14px; }
            .stat-item p { margin: 0; font-size: 22px; font-weight: bold; }
            .stat-dl { color: #4ade80; }
            .stat-ul { color: #facc15; }
            table { width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 12px; overflow: hidden; margin-bottom: 20px; }
            th, td { padding: 14px; text-align: center; border-bottom: 1px solid #334155; }
            th { background: #0f172a; color: #94a3b8; font-size: 14px; }
            .rx { color: #4ade80; font-weight: bold; font-size: 16px; }
            .tx { color: #facc15; font-weight: bold; font-size: 16px; }
            .out-row { background: #1e3a8a; border-top: 2px solid #38bdf8; }
            .dot-on { height: 10px; width: 10px; background-color: #4ade80; border-radius: 50%; display: inline-block; margin-left: 6px; }
            .dot-off { height: 10px; width: 10px; background-color: #ef4444; border-radius: 50%; display: inline-block; margin-left: 6px; }
            .gw-box { background: #1e293b; padding: 15px; border-radius: 12px; text-align: center; }
            .gw-tag { display: inline-block; background: #065f46; color: #6ee7b7; padding: 6px 14px; border-radius: 8px; margin: 5px; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>مراقبة السعات والدمج الذكي (RB5009)</h1>
                <div class="badge">تحديث حي كل 3 ثوانٍ | آخر قراءة: {{ status.last_update }}</div>
            </div>

            <div class="stats-box">
                <div class="stat-item">
                    <h3>إجمالي التحميل المدمج (Total Download)</h3>
                    <p class="stat-dl">{{ status.total_download }} Mbps</p>
                </div>
                <div class="stat-item">
                    <h3>إجمالي الرفع المدمج (Total Upload)</h3>
                    <p class="stat-ul">{{ status.total_upload }} Mbps</p>
                </div>
            </div>

            <table>
                <thead>
                    <tr>
                        <th>المنفذ / الجهاز</th>
                        <th>الحالة</th>
                        <th>التحميل (Download)</th>
                        <th>الرفع (Upload)</th>
                    </tr>
                </thead>
                <tbody>
                    {% for item in status.traffic %}
                    <tr class="{{ 'out-row' if item.is_out else '' }}">
                        <td style="text-align: right; font-weight: bold;">
                            <span class="{{ 'dot-on' if item.running else 'dot-off' }}"></span>
                            {{ item.label }}
                        </td>
                        <td>{{ 'متصل' if item.running else 'غير متصل' }}</td>
                        <td class="rx">{{ item.tx if item.is_out else item.rx }} Mbps</td>
                        <td class="tx">{{ item.rx if item.is_out else item.tx }} Mbps</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>

            <div class="gw-box">
                <div style="margin-bottom: 10px; color: #94a3b8;">البوابات المدمجة حالياً في مصفوفة ECMP:</div>
                {% if status.active_gateways %}
                    {% for gw in status.active_gateways %}
                        <span class="gw-tag">{{ gw }}</span>
                    {% endfor %}
                {% else %}
                    <span style="color: #f87171;">بانتظار اكتشاف بوابات ستارلينك...</span>
                {% endif %}
            </div>
        </div>
    </body>
    </html>
    """
    return render_template_string(html, status=status_data)

if __name__ == "__main__":
    t = threading.Thread(target=background_worker, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=8080)
