FROM python:3.9-slim

WORKDIR /app

# تثبيت المكتبات اللازمة للاتصال والعمل
RUN pip install --no-cache-dir requests urllib3

# نسخ ملف التطبيق إلى داخل الحاوية
COPY app.py /app/app.py

# فتح منفذ الـ Flask
EXPOSE 8080

# تشغيل التطبيق عند الإقلاع
CMD ["python", "app.py"]
