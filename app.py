import time
import json
from flask import Flask, render_template_string

app = Flask(__name__)

# مسار ملف الحالة المحلي داخل الحاوية (يمكن ربطه بـ volume على الفلاشة)
STATUS_FILE = "/app/status.json"

@app.route("/")
def index():
    status_data = {
        "traffic": [],
        "total_download": 0.0,
        "total_upload": 0.0,
        "last_update": "في انتظار التحديث..."
    }
    
    try:
        with open(STATUS_FILE, "r", encoding="utf-8") as f:
            status_data = json.load(f)
    except Exception as e:
        print(f"Error reading status file: {e}")
        # بيانات افتراضية لضمان عدم توقف الواجهة
        for i in range(1, 8):
            status_data["traffic"].append({
                "id": f"ether{i}",
                "label": f"ستارلينك {i}",
                "rx": 0.0,
                "tx": 0.0,
                "running": False,
                "is_out": False
            })
        status_data["traffic"].append({
            "id": "ether8",
            "label": "خروج المشتركين",
            "rx": 0.0,
            "tx": 0.0,
            "running": True,
            "is_out": True
        })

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
            .speed-cards { display: flex; gap: 15px; margin-bottom: 20px; }
            .card { flex: 1; background: #1e293b; padding: 15px; border-radius: 14px; text-align: center; border: 1px solid #334155; box-shadow: 0 4px 6px rgba(0,0,0,0.2); }
            .card h3 { margin: 0 0 10px 0; color: #94a3b8; font-size: 13px; }
            .card .val { font-size: 22px; font-weight: bold; }
            .dl-val { color: #4ade80; }
            .ul-val { color: #facc15; }
            .gauge-container { background: #1e293b; padding: 25px; border-radius: 20px; text-align: center; margin-bottom: 20px; border: 1px solid #334155; }
            .gauge-circle { width: 180px; height: 180px; border-radius: 50%; border: 8px solid #334155; border-top-color: #38bdf8; border-right-color: #4ade80; margin: auto; display: flex; flex-direction: column; align-items: center; justify-content: center; }
            .gauge-value { font-size: 28px; font-weight: bold; color: #fff; }
            .gauge-unit { font-size: 14px; color: #38bdf8; margin-top: 5px; }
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
            <div class="gauge-container">
                <div class="gauge-circle">
                    <div class="gauge-value">{{ status.total_download }}</div>
                    <div class="gauge-unit">Mbps إجمالي السرعة</div>
                </div>
            </div>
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
    app.run(host="0.0.0.0", port=8080)
