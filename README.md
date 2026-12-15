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
