# استخدام صورة بايثون خفيفة ومستقرة
FROM python:3.9-slim

# تعيين مجلد العمل داخل الحاوية
WORKDIR /app

# تثبيت الحزم والمكتبات الضرورية (Flask وغيرها)
RUN pip install --no-cache-dir flask requests urllib3

# نسخ ملف التطبيق إلى داخل الحاوية
COPY app.py /app/app.py

# فتح المنفذ الخاص بالتطبيق
EXPOSE 8080

# أمر تشغيل السيرفر عند الإقلاع
CMD ["python", "app.py"]
