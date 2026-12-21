# Android entry point for Buildozer.
# shop_app.py remains the original application file.
import os
import traceback

import shop_app
from kivy.app import App

def run_app():
    app = shop_app.ShopMobileApp()

    # APK assets are read-only. Keep the SQLite database and generated
    # documents in Android's private, writable application directory.
    data_dir = app.user_data_dir
    shop_app.BASE_DIR = data_dir
    shop_app.DB_PATH = os.path.join(data_dir, "shop.db")
    shop_app.DB = shop_app.DB_PATH
    shop_app.HERE = data_dir
    shop_app.INVOICES_DIR = os.path.join(data_dir, "invoices")
    shop_app.CRASH_LOG_PATH = os.path.join(data_dir, "crash_log.txt")

    shop_app._ensure_dirs()
    shop_app.load_persian_font()
    app.run()

if __name__ == "__main__":
    try:
        run_app()
    except BaseException as exc:
        try:
            shop_app._log_crash(exc)
        except Exception:
            traceback.print_exc()
        raise
