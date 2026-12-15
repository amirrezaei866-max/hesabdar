# hesabdar.# حسابداری فروشگاه — اپلیکیشن اندروید (Kivy / Buildozer)

این اپلیکیشن شامل موارد زیر است: نمایش وضعیت و نسخه، لاگ قابل مشاهده و اسکرول‌شدنی،
ذخیره لاگ در `startup.log`، مقداردهی SQLite زیر `App.user_data_dir` و جدول `products`،
پشتیبانی فونت وزیر.

## ساختار پروژه

```
shop_mobile.py                  # کد اصلی اپ
buildozer.spec                  # تنظیمات بیلد اندروید
requirements.txt
fonts/Vazir.ttf                 # فونت وزیر (اگر موجود بود)
.github/workflows/build-android.yml
README.md
```

## پوش روی GitHub

```bash
git init
git add .
git commit -m "Shop Accounting Android app"
git branch -M main
git remote add origin https://github.com/<USERNAME>/<REPO>.git
git push -u origin main
```

## دیدن خطاها و دانلود APK از GitHub Actions

1. وارد ریپو در GitHub شوید → تب **Actions**.
2. روی اجرای **Build Android APK** کلیک کنید (با push به شاخه `main` خودکار شروع می‌شود،
   یا دستی: **Run workflow**).
3. برای دیدن خطاها: لاگ هر step را باز کنید؛ خطاهای Buildozer / کرش بیلد همان‌جا مشخص می‌شوند.
4. خروجی موفق: پایین صفحه اجرا، بخش **Artifacts** → فایل `shop-accounting-debug-apk`
   (داخل آن APK دیباگ است). این Artifact دانلود و روی گوشی تست می‌شود.

در خود اپ هم لاگ شروع روی صفحه نمایش داده می‌شود و در مسیر `user_data_dir/startup.log` ذخیره می‌گردد.

## بیلد محلی (اختیاری، روی لینوکس)

```bash
pip install -r requirements.txt
buildozer -v android debug
# APK در پوشه bin/ ساخته می‌شود
```

## توسعه

منطق واقعی فروش/انبار را به‌صورت ماژول‌های جداگانه به `shop_mobile.py` اضافه کنید؛
دیتابیس از قبل در `App.user_data_dir/shop_accounting.db` ساخته می‌شود.

