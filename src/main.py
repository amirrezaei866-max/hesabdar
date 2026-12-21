import os as _os
_os.environ.setdefault('KIVY_NO_ARGS', '1')
_os.environ.setdefault('KIVY_NO_CONSOLELOG', '1')
APP_TITLE = 'Hesabdari Forooshgah'
import os, sqlite3, datetime, base64, tempfile
try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except Exception:
    BASE_DIR = os.getcwd()
FONTS_DIR = os.path.join(BASE_DIR, 'fonts')
FONT_PATH = os.path.join(FONTS_DIR, 'Vazir.ttf')
DB_PATH = os.path.join(BASE_DIR, 'shop.db')
INVOICES_DIR = os.path.join(BASE_DIR, 'invoices')
CRASH_LOG_PATH = os.path.join(BASE_DIR, 'crash_log.txt')

HERE = BASE_DIR
DB = DB_PATH

def _ensure_dirs():
    for _d in (BASE_DIR, FONTS_DIR, INVOICES_DIR):
        try:
            os.makedirs(_d, exist_ok=True)
        except Exception:
            pass
_ensure_dirs()
import sys as _sys, traceback as _tb, datetime as _dt

def _crash_log_path():
    _base = BASE_DIR
    for _cand in (os.environ.get('SHOPACCOUNTING_CRASH_DIR'), BASE_DIR, os.getcwd()):
        if _cand:
            try:
                p = os.path.join(_cand, 'crash_log.txt')
                with open(p, 'a', encoding='utf-8') as _f:
                    _f.write('')
                return p
            except Exception:
                continue
    return os.path.join(os.getcwd(), 'crash_log.txt')

def _log_crash(exc=None):
    tb_text = _tb.format_exc() if exc is None else ''.join(_tb.format_exception(type(exc), exc, exc.__traceback__))
    stamp = _dt.datetime.now().isoformat(timespec='seconds')
    header = f'\n===== CRASH {stamp} =====\n{tb_text}'
    print(header, file=_sys.stderr, flush=True)
    print(header, flush=True)
    try:
        p = _crash_log_path()
        with open(p, 'a', encoding='utf-8') as f:
            f.write(header)
        print(f'[ShopAccounting] Crash written to: {p}', file=_sys.stderr, flush=True)
        print(f'[ShopAccounting] Crash written to: {p}', flush=True)
        return p
    except Exception as e2:
        print(f'[ShopAccounting] Could not write crash log: {e2!r}', file=_sys.stderr, flush=True)
        return None

def _global_excepthook(exctype, value, tb):
    _tb.print_exception(exctype, value, tb, file=_sys.stderr)
    try:
        _log_crash(value)
    except Exception:
        pass
_sys.excepthook = _global_excepthook
try:
    import threading as _th

    def _thread_hook(args):
        _tb.print_exception(args.exc_type, args.exc_value, args.exc_traceback, file=_sys.stderr)
        try:
            _log_crash(args.exc_value)
        except Exception:
            pass
    _th.excepthook = _thread_hook
except Exception:
    pass
import kivy
from kivy.app import App
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.popup import Popup
from kivy.core.text import LabelBase
try:
    from arabic_reshaper import arabic_reshaper as _arabic_reshaper
    from bidi.algorithm import get_display as _bidi_get_display
    _HAS_PERSIAN_SHAPING = True
except Exception:
    _arabic_reshaper = None
    _bidi_get_display = None
    _HAS_PERSIAN_SHAPING = False

def fa(s):
    text = str(s)
    if _HAS_PERSIAN_SHAPING and any('\u0600' <= c <= '\u06ff' for c in text):
        try:
            return _bidi_get_display(_arabic_reshaper.reshape(text))
        except Exception:
            return text
    return text

def load_persian_font():
    for font in (FONT_PATH, os.path.join(FONTS_DIR, 'Vazir.ttf'), os.path.join(BASE_DIR, 'Vazir.ttf'), os.path.join(BASE_DIR, 'src', 'fonts', 'Vazir.ttf')):
        if os.path.isfile(font):
            LabelBase.register(name='Vazir', fn_regular=font)
            LabelBase.register(name='Roboto', fn_regular=font)
            return font
    # Pydroid may execute a temporary copy of this script, so the bundled
    # project font is not always beside __file__. Use Kivy's bundled font
    # as a safe fallback so missing Vazir.ttf cannot stop UI construction.
    fallback = os.path.join(os.path.dirname(kivy.__file__), 'data', 'fonts', 'Roboto-Regular.ttf')
    if os.path.isfile(fallback):
        LabelBase.register(name='Vazir', fn_regular=fallback)
        return fallback
    return None
load_persian_font()
MANAGER_PIN = '1234'
EXIT_CODE = '999'

def conn():
    _ensure_dirs()
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS product(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE, name TEXT, unit TEXT,
            stock REAL DEFAULT 0, min REAL DEFAULT 0, expiry TEXT,
            sale_price REAL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS sale(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice TEXT, date TEXT, pid INT, qty REAL,
            buyer TEXT, seller TEXT, producer TEXT,
            sale_price REAL, discount REAL DEFAULT 0, paid REAL DEFAULT 0,
            vazaiet TEXT DEFAULT 'ثبت'
        );
        CREATE TABLE IF NOT EXISTS audit(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT, vazaiet TEXT DEFAULT 'open'
        );
        CREATE TABLE IF NOT EXISTS count(
            aid INT, pid INT, system REAL, c1 REAL, c2 REAL, c3 REAL,
            PRIMARY KEY(aid,pid)
        );
        CREATE TABLE IF NOT EXISTS discrepancy(
            aid INT, pid INT, physical REAL, vazaiet TEXT DEFAULT 'pending',
            PRIMARY KEY(aid,pid)
        );
        CREATE TABLE IF NOT EXISTS lot(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pid INT NOT NULL, date TEXT,
            qty REAL NOT NULL CHECK(qty>0),
            price REAL NOT NULL CHECK(price>0),
            expiry TEXT, vazaiet TEXT DEFAULT 'ثبت',
            invoice TEXT, seller TEXT, producer TEXT,
            shop_code TEXT, producer_code TEXT,
            sale_price REAL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS accounting(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL UNIQUE,
            invoice TEXT, date TEXT, pid INTEGER, qty REAL,
            buyer TEXT, seller TEXT, producer TEXT,
            sale_price REAL, discount REAL DEFAULT 0, paid REAL DEFAULT 0,
            payment_method TEXT, main_table_total REAL,
            profit REAL, remaining REAL, vazaiet TEXT DEFAULT 'ثبت'
        );
        CREATE TABLE IF NOT EXISTS purchase_voucher(
            invoice TEXT PRIMARY KEY,
            date TEXT NOT NULL,
            vazaiet TEXT NOT NULL DEFAULT 'ثبت',
            seller TEXT, producer TEXT, shop_code TEXT, producer_code TEXT,
            paid REAL DEFAULT 0,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS main(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK(kind IN ('purchase','sale')),
            source_id INTEGER NOT NULL,
            invoice TEXT, date TEXT,
            pid INTEGER, code TEXT, name TEXT, unit TEXT,
            min_stock REAL DEFAULT 0, expiry TEXT,
            qty REAL,
            price REAL, sale_price REAL,
            discount REAL DEFAULT 0, paid REAL DEFAULT 0, payment_method TEXT,
            buyer TEXT, seller TEXT, producer TEXT,
            vazaiet TEXT DEFAULT 'ثبت',
            UNIQUE(kind, source_id)
        );
        CREATE INDEX IF NOT EXISTS idx_lot_pid_vazaiet ON lot(pid,vazaiet,id);
        CREATE TRIGGER IF NOT EXISTS trg_main_from_lot AFTER INSERT ON lot BEGIN
            INSERT OR IGNORE INTO main(kind,source_id,invoice,date,pid,code,name,unit,min_stock,expiry,qty,price,seller,producer,vazaiet)
            SELECT 'purchase',NEW.id,NEW.invoice,NEW.date,NEW.pid,p.code,p.name,p.unit,p.min,NEW.expiry,NEW.qty,NEW.price,NEW.seller,NEW.producer,NEW.vazaiet FROM product p WHERE p.id=NEW.pid;
        END;
        CREATE TRIGGER IF NOT EXISTS trg_main_from_sale AFTER INSERT ON sale BEGIN
            INSERT OR IGNORE INTO main(kind,source_id,invoice,date,pid,code,name,unit,min_stock,expiry,qty,sale_price,discount,paid,buyer,seller,producer,vazaiet)
            SELECT 'sale',NEW.id,NEW.invoice,NEW.date,NEW.pid,p.code,p.name,p.unit,p.min,p.expiry,NEW.qty,NEW.sale_price,NEW.discount,NEW.paid,NEW.buyer,NEW.seller,NEW.producer,NEW.vazaiet FROM product p WHERE p.id=NEW.pid;
            INSERT OR IGNORE INTO main(kind,source_id,invoice,date,pid,qty,sale_price,discount,paid,buyer,seller,producer,vazaiet)
            SELECT 'sale',NEW.id,NEW.invoice,NEW.date,NEW.pid,NEW.qty,NEW.sale_price,NEW.discount,NEW.paid,NEW.buyer,NEW.seller,NEW.producer,NEW.vazaiet WHERE NOT EXISTS(SELECT 1 FROM product WHERE id=NEW.pid);
        END;
        CREATE TRIGGER IF NOT EXISTS trg_main_vazaiet_sale AFTER UPDATE OF vazaiet ON sale BEGIN
            UPDATE main SET vazaiet=NEW.vazaiet WHERE kind='sale' AND source_id=NEW.id;
        END;
        """)
        expire_lots(c)

_FA_DIGITS = str.maketrans('0123456789', '0123456789')
_AR_DIGITS = str.maketrans('0123456789', '0123456789')

def num(x):
    try:
        return float(str(x).translate(_FA_DIGITS).translate(_AR_DIGITS).replace(',', '').replace(',', '').strip())
    except Exception:
        return 0.0
BUY_PRICE_REQUIRED_MSG = 'Gheymat kharid ejbari ast va bayad bozorgtar az sefr bashad'

def parse_price(x):
    if x is None or str(x).strip() == '':
        return None
    try:
        v = float(str(x).translate(_FA_DIGITS).translate(_AR_DIGITS).replace(',', '').replace(',', '').strip())
    except Exception:
        return None
    return v if v > 0 else None

# وضعیت‌های یکدست اقلام (هم لات و هم حواله خرید، هم‌نام در همه جدول‌ها)
# ترتیب از پایین‌ترین تا بالاترین؛ وضعیت حواله/جدول = پایین‌ترین وضعیت اقلامش،
# و فقط وقتی همه اقلام «بسته» باشند خود جدول «بسته» می‌شود.
# وضعیت‌های خرید (هر قلم حواله خرید / purchase_voucher.vazaiet)؛ 'پندینگ' = در انتظار انبار (در کد از قبل همین است)
PURCHASE_VAZAIET = ['ثبت', 'در انتظار انبار', 'تحویل انبار', 'بسته شد', 'برگشت از انبار', 'برگشت خرید']
PURCHASE_VAZAIET_ALIAS = {'پندینگ': 'در انتظار انبار', 'تحویل به انبار': 'تحویل انبار', 'بسته': 'بسته شد'}
# وضعیت‌های انبار (هر قلم / lot.vazaiet)
WAREHOUSE_VAZAIET = ['ثبت', 'تحویل فروش', 'خروج از انبار', 'بسته', 'برگشت فروش', 'منقضی', 'عودت', 'منهدم', 'فروش منقضی']
# وضعیت‌های فروش (هر قلم / sale.vazaiet)
SALE_VAZAIET = ['ثبت', 'تأیید', 'تحویل مشتری', 'صدور فاکتور', 'بسته', 'برگشت فاکتور']
# وضعیت‌های فاکتور در حسابداری (هر قلم / accounting.vazaiet)
INVOICE_VAZAIET = ['ثبت', 'در انتظار تسویه', 'بسته']
LOT_STATUS_ORDER = {'ثبت': 0, 'پندینگ': 1, 'تحویل به انبار': 2, 'تحویل فروش': 3, 'خروج از انبار': 4, 'برگشت فروش': 5, 'منقضی': 5, 'عودت': 5, 'منهدم': 5, 'فروش منقضی': 5, 'بسته': 6}
SALE_STATUS_ORDER = {'ثبت': 0, 'برگشت فاکتور': 1, 'تأیید': 1, 'تحویل مشتری': 2, 'در انتظار فاکتور': 2, 'صدور فاکتور': 3, 'بسته': 4}
INVOICE_STATUS_ORDER = {'ثبت': 0, 'در انتظار تسویه': 1, 'در حال دریافت': 1, 'بسته': 2}

def _lowest_vazaiet(vazaietes, order):
    vals = [x for x in (vazaietes or []) if x in order]
    if not vals:
        return 'ثبت'
    if all(v == 'بسته' for v in vals):
        return 'بسته'
    return min(vals, key=lambda v: order[v])

def sync_purchase_voucher_vazaiet(c, invoice):
    if not invoice:
        return
    rows = c.execute("SELECT vazaiet FROM lot WHERE invoice=? AND qty>0", (invoice,)).fetchall()
    if rows:
        st = _lowest_vazaiet([r[0] for r in rows], LOT_STATUS_ORDER)
        st = {'بسته': 'بسته شد', 'تحویل فروش': 'تحویل انبار', 'خروج از انبار': 'تحویل انبار', 'عودت': 'برگشت خرید'}.get(st, PURCHASE_VAZAIET_ALIAS.get(st, st))
        c.execute("UPDATE purchase_voucher SET vazaiet=? WHERE invoice=?", (st, invoice))

def expire_lots(c):
    """اقلام گذشته از تاریخ انقضا: اول «منقضی»، بعد «عودت» به شرکت؛ موجودی انبار کسر می‌شود
    و حواله خرید آن قلم «برگشت از انبار» می‌شود. فقط اقلامی که هنوز در انبار هستند."""
    rows = c.execute("SELECT id,pid,qty,vazaiet,invoice FROM lot WHERE vazaiet IN ('ثبت','پندینگ','تحویل به انبار') AND expiry IS NOT NULL AND expiry<>'' AND date(expiry) IS NOT NULL AND date(expiry)<date('now')").fetchall()
    invoices = set()
    for r in rows:
        c.execute("UPDATE lot SET vazaiet='منقضی' WHERE id=?", (r[0],))
        if r[3] == 'تحویل به انبار':
            c.execute("UPDATE product SET stock=stock-? WHERE id=?", (r[2], r[1]))
        c.execute("UPDATE lot SET vazaiet='عودت' WHERE id=?", (r[0],))
        if r[4]:
            invoices.add(r[4])
    for inv in invoices:
        c.execute("UPDATE purchase_voucher SET vazaiet='برگشت خرید' WHERE invoice=?", (inv,))
    return len(rows)

def active_lot_stock(c, pid):
    return c.execute("SELECT COALESCE(SUM(qty),0) FROM lot WHERE pid=? AND vazaiet='تحویل به انبار'", (pid,)).fetchone()[0]

def total_lot_stock(c, pid):
    return c.execute("SELECT COALESCE(SUM(qty),0) FROM lot WHERE pid=? AND vazaiet IN ('تحویل به انبار','پندینگ','ثبت')", (pid,)).fetchone()[0]

def promote_lot(c, pid):
    active = c.execute("SELECT id FROM lot WHERE pid=? AND vazaiet='تحویل به انبار' ORDER BY id LIMIT 1", (pid,)).fetchone()
    if active:
        return
    nxt = c.execute("SELECT * FROM lot WHERE pid=? AND vazaiet IN ('پندینگ','ثبت') AND qty>0 ORDER BY id LIMIT 1", (pid,)).fetchone()
    if nxt and (nxt['sale_price'] or 0) > 0:
        c.execute("UPDATE lot SET vazaiet='تحویل به انبار' WHERE id=?", (nxt['id'],))
        c.execute('UPDATE product SET expiry=? WHERE id=?', (nxt['expiry'], pid))
        try:
            if (nxt['sale_price'] or 0) > 0:
                c.execute('UPDATE product SET sale_price=? WHERE id=?', (nxt['sale_price'], pid))
        except Exception:
            pass
        if nxt['invoice']:
            sync_purchase_voucher_vazaiet(c, nxt['invoice'])

def consume_lots(c, pid, qty):
    out = []
    need = qty
    while need > 1e-09:
        promote_lot(c, pid)
        lot = c.execute("SELECT * FROM lot WHERE pid=? AND vazaiet='تحویل به انبار' ORDER BY id LIMIT 1", (pid,)).fetchone()
        if not lot:
            raise ValueError('Mojoodi mahmooleh baraye foroosh kafi nist')
        take = min(lot['qty'], need)
        out.append((lot['price'], take))
        if take >= lot['qty'] - 1e-09:
            c.execute("UPDATE lot SET vazaiet='بسته' WHERE id=?", (lot['id'],))
        else:
            c.execute('UPDATE lot SET qty=qty-? WHERE id=?', (take, lot['id']))
        need -= take
    return out

def invalid_msg(label):
    return f'{label} namotabar ast (khali, sefr, manfi ya gheyr adadi). Dobare vared konid. Baraye khoroj az in voroodi adad {EXIT_CODE} ra vared konid'

def is_exit(text):
    return str(text).strip() == EXIT_CODE

def write_daily_invoice(inv, today, buyer, seller, producer, paid, rows, received=0):
    total = sum((row[3] * row[4] - row[5] for row in rows))
    outdir = INVOICES_DIR
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, f'invoices_{today}.txt')
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    lines = ['=' * 64, f'Havale foroosh: {inv}', f"Tarikh va saat sabt khodkar: {now} | Kharidar: {buyer or '-'} | Forooshande: {seller or '-'} | Tolidkonande: {producer or '-'}", '-' * 64, 'Radif | Kod kala | Kala | Vahed | Tedad | Gheymat vahed | Takhfif | Mablagh radif (Tedad x Gheymat - Takhfif)']
    for idx, row in enumerate(rows, 1):
        code, name, unit, qty, price, disc, bp = row
        lines.append(f'{idx} | {code} | {name} | {unit} | {qty} | {price} | {disc} | {qty * price - disc}')
    lines += ['-' * 64, f'Jam mablagh: {total} | Daryafti: {received} | Mandeh bestankari: {total - received}', '=' * 64, '']
    with open(path, 'a', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    return path

def write_daily_purchase_invoice(inv, today, seller, producer, rows, paid=0):
    total = sum((row[3] * row[4] for row in rows))
    outdir = INVOICES_DIR
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, f'purchase_invoices_{today}.txt')
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    lines = ['=' * 64, f'Havale kharid: {inv}', f"Tarikh va saat sabt khodkar: {now} | Taminkonande: {seller or '-'} | Tolidkonande: {producer or '-'}", '-' * 64, 'Radif | Kod kala | Kala | Vahed | Tedad kharid | Gheymat kharid | Engheza | Mablagh radif (Tedad x Gheymat)']
    for idx, row in enumerate(rows, 1):
        code, name, unit, qty, price, expiry = row
        lines.append(f'{idx} | {code} | {name} | {unit} | {qty} | {price} | {expiry or "-"} | {qty * price}')
    lines += ['-' * 64, f'Jam mablagh kharid: {total} | Pardakht shodeh: {paid} | Mandeh: {total - paid}', '=' * 64, '']
    with open(path, 'a', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    return path

def write_rows_to_xlsx(rows, path):
    """ارسال عمومی به اکسل: rows = لیست ردیف‌ها (ردیف اول = سربرگ). فایل xlsx واقعی با کتابخانه استاندارد."""
    import zipfile as _zip
    from xml.sax.saxutils import escape as _esc
    def _col(i):
        c = ''
        i += 1
        while i:
            i, r = divmod(i - 1, 26)
            c = chr(65 + r) + c
        return c
    def _cell(i, j, v):
        ref = f'{_col(j)}{i}'
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return f'<c r="{ref}"><v>{v}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{_esc(str(v if v is not None else ""))}</t></is></c>'
    sheet_rows = ''.join(f'<row r="{i+1}">' + ''.join(_cell(i+1, j, v) for j, v in enumerate(r)) + '</row>' for i, r in enumerate(rows))
    sheet = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + sheet_rows + '</sheetData></worksheet>'
    wb = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/></sheets></workbook>'
    wbrels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/package/relationships" Target="xl/workbook.xml"/></Relationships>'
    ct = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>'
    with _zip.ZipFile(path, 'w', _zip.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct); z.writestr('_rels/.rels', rels)
        z.writestr('xl/workbook.xml', wb)
        z.writestr('xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml', sheet)
    return path

class ShopMobileApp(App):
    title = 'Hesabdari Forooshgah'

    def __init__(self, **kw):
        super().__init__(**kw)
        self.cart = []
        self.aid = None

    def build(self):
        init_db()
        root = BoxLayout(orientation='vertical')

        sections = [
            ('Foroosh', self.sale_tab),
            ('Kharid', self.purchase_tab),
            ('Anbar', self.stocktake_tab),
            ('Hesabdari', self.accounting_tab),
        ]

        def show_home(*_):
            root.clear_widgets()
            for title, builder in sections:
                button = self.btn(title)
                button.size_hint_y = 1
                button.bind(on_release=lambda _button, t=title, b=builder: open_section(t, b))
                root.add_widget(button)

        def open_section(title, builder):
            root.clear_widgets()
            header = BoxLayout(orientation='horizontal', size_hint_y=None, height=48, spacing=6)
            header.add_widget(Label(text=fa(title), font_name='Vazir'))
            back = self.btn('Bazgasht')
            back.size_hint_x = None
            back.width = 110
            back.bind(on_release=show_home)
            header.add_widget(back)
            root.add_widget(header)
            root.add_widget(builder())

        show_home()
        return root

    def form(self, fields):
        lay = BoxLayout(orientation='vertical', spacing=4, padding=8, size_hint_y=None)
        lay.bind(minimum_height=lay.setter('height'))
        inputs = {}
        for key, label in fields:
            lay.add_widget(Label(text=fa(label), font_name='Vazir', size_hint_y=None, height=26))
            ti = TextInput(font_name='Vazir', multiline=False, size_hint_y=None, height=42)
            lay.add_widget(ti)
            inputs[key] = ti
        return (lay, inputs)

    def _col_widths(self, rows, extra=0):
        n = max((len(r) for r in rows), default=0)
        widths = []
        for i in range(n):
            mx = 0
            for r in rows:
                if i < len(r):
                    mx = max(mx, len(fa(str(r[i]))))
            widths.append(max(90, mx * 9 + 24))
        if extra:
            widths.append(extra)
        return widths

    def _grid_table(self, rows, widths, actions_fn=None, action_w=110):
        grid = GridLayout(cols=len(widths), spacing=2, padding=4, size_hint=(None, None))
        grid.bind(minimum_height=grid.setter('height'), minimum_width=grid.setter('width'))
        for r in rows:
            for i, w in enumerate(widths):
                if action_w and i == len(widths) - 1 and actions_fn is not None:
                    break
                val = r[i] if i < len(r) else ''
                grid.add_widget(Label(text=fa(str(val)), font_name='Vazir', size_hint=(None, None), width=w, height=34, halign='center', valign='middle', text_size=(w - 6, None)))
            if actions_fn is not None:
                acts = actions_fn(r) or []
                if acts:
                    b = Button(text=fa('Gozineha'), font_name='Vazir', size_hint=(None, None), width=action_w, height=34)
                    b.bind(on_release=lambda *_, acts=acts: self.show_actions_popup(acts))
                    grid.add_widget(b)
                else:
                    grid.add_widget(Label(text='', size_hint=(None, None), width=action_w, height=34))
        return grid

    def listing(self, rows, export_name=None):
        rows = [tuple(r) for r in rows]
        widths = self._col_widths(rows)
        grid = self._grid_table(rows, widths)
        sv = ScrollView(do_scroll_x=True, do_scroll_y=True)
        sv.add_widget(grid)
        if export_name:
            top = BoxLayout(orientation='vertical')
            eb = self.btn('Khoruji Excel Jadval')
            eb.bind(on_release=lambda *_: self.export_to_excel(rows, export_name))
            top.add_widget(eb); top.add_widget(sv)
            return top
        return sv

    def voucher_list(self, header, rows, actions_fn=None):
        rows = [tuple(r) for r in rows]
        all_rows = [tuple(header)] + rows
        widths = self._col_widths(all_rows, extra=110)
        grid = GridLayout(cols=len(widths), spacing=2, padding=4, size_hint=(None, None))
        grid.bind(minimum_height=grid.setter('height'), minimum_width=grid.setter('width'))
        for i, w in enumerate(widths[:-1]):
            val = header[i] if i < len(header) else ''
            grid.add_widget(Label(text=fa(str(val)), font_name='Vazir', size_hint=(None, None), width=w, height=34, halign='center', valign='middle', text_size=(w - 6, None)))
        grid.add_widget(Label(text='', size_hint=(None, None), width=widths[-1], height=34))
        for r in rows:
            for i, w in enumerate(widths[:-1]):
                val = r[i] if i < len(r) else ''
                grid.add_widget(Label(text=fa(str(val)), font_name='Vazir', size_hint=(None, None), width=w, height=34, halign='center', valign='middle', text_size=(w - 6, None)))
            if actions_fn:
                acts = actions_fn(r) or []
                if acts:
                    b = Button(text=fa('Gozineha'), font_name='Vazir', size_hint=(None, None), width=widths[-1], height=34)
                    b.bind(on_release=lambda *_, acts=acts: self.show_actions_popup(acts))
                    grid.add_widget(b)
                else:
                    grid.add_widget(Label(text='', size_hint=(None, None), width=widths[-1], height=34))
            else:
                grid.add_widget(Label(text='', size_hint=(None, None), width=widths[-1], height=34))
        sv = ScrollView(do_scroll_x=True, do_scroll_y=True)
        sv.add_widget(grid)
        return sv

    def show_actions_popup(self, actions):
        box = BoxLayout(orientation='vertical', spacing=8, padding=10)
        popup = Popup(title=fa('Gozineha'), content=box, size_hint=(0.9, 0.6))
        for label, fn in actions:
            b = Button(text=fa(label), font_name='Vazir', size_hint_y=None, height=50)
            def make(fn=fn):
                def press(*_):
                    popup.dismiss()
                    fn()
                return press
            b.bind(on_release=make())
            box.add_widget(b)
        popup.open()
        return popup

    def export_to_excel(self, rows, name):
        """ارسال عمومی هر جدول/حواله به اکسل"""
        try:
            out_dir = os.path.join(BASE_DIR, 'exports')
            os.makedirs(out_dir, exist_ok=True)
            fname = ''.join(ch if ch.isalnum() or ch in '-_' else '_' for ch in str(name)) + '.xlsx'
            path = write_rows_to_xlsx([tuple(r) for r in rows], os.path.join(out_dir, fname))
            Popup(title=fa('خروجی اکسل'), content=Label(text=fa('خروجی اکسل آماده شد: ' + path), font_name='Vazir'), size_hint=(0.9, 0.35)).open()
            return path
        except Exception as exc:
            Popup(title=fa('خروجی اکسل'), content=Label(text=fa('خطا در خروجی اکسل: ' + str(exc)), font_name='Vazir'), size_hint=(0.9, 0.35)).open()

    def confirm_and_delete(self, title, delete_fn):
        """حذف عمومی با تأیید؛ delete_fn(c) داخل تراکنش اجرا می‌شود"""
        box = BoxLayout(orientation='vertical', spacing=8, padding=10)
        box.add_widget(Label(text=fa(title + ' حذف شود؟'), font_name='Vazir'))
        row = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=50)
        popup = Popup(title=fa('حذف'), content=box, size_hint=(0.85, 0.4))
        def do_delete(*_):
            try:
                with conn() as c:
                    delete_fn(c)
                popup.dismiss()
                Popup(title=fa('حذف'), content=Label(text=fa('حذف انجام شد. دوباره وارد بخش شوید.'), font_name='Vazir'), size_hint=(0.85, 0.35)).open()
            except Exception as exc:
                Popup(title=fa('حذف'), content=Label(text=fa('خطا در حذف: ' + str(exc)), font_name='Vazir'), size_hint=(0.85, 0.35)).open()
        yes = Button(text=fa('Bale, Hozf Kon'), font_name='Vazir'); yes.bind(on_release=do_delete)
        no = Button(text=fa('Enseraf'), font_name='Vazir'); no.bind(on_release=lambda *_: popup.dismiss())
        row.add_widget(yes); row.add_widget(no); box.add_widget(row); popup.open()

    def delete_purchase_invoice(self, inv):
        """برگشت از انبار اگر کالا تحویل انبار شده باشد؛ وگرنه حذف مستقیم حواله خرید و اقلامش"""
        def fn(c):
            lots = c.execute("SELECT id,pid,qty,vazaiet FROM lot WHERE invoice=?", (inv,)).fetchall()
            delivered = [l for l in lots if l['vazaiet'] not in ('ثبت', 'پندینگ')]
            if delivered:
                for l in lots:
                    if l['vazaiet'] == 'تحویل به انبار':
                        c.execute('UPDATE product SET stock=stock-? WHERE id=?', (l['qty'], l['pid']))
                    c.execute("UPDATE lot SET vazaiet='برگشت از انبار' WHERE id=?", (l['id'],))
                c.execute("UPDATE purchase_voucher SET vazaiet='برگشت از انبار' WHERE invoice=?", (inv,))
            else:
                c.execute('DELETE FROM lot WHERE invoice=?', (inv,))
                c.execute('DELETE FROM purchase_voucher WHERE invoice=?', (inv,))
        self.confirm_and_delete('حواله خرید ' + str(inv), fn)

    def delete_sale_invoice(self, inv):
        """برگشت فاکتور: فروش و حسابداری حذف، کالا به انبار برمی‌گردد (برگشت فروش)، خرید برگشت از انبار می‌خورد"""
        def fn(c):
            rows = c.execute('SELECT id,pid,qty FROM sale WHERE invoice=?', (inv,)).fetchall()
            for r in rows:
                c.execute('UPDATE product SET stock=stock+? WHERE id=?', (r['qty'], r['pid']))
                lot = c.execute("SELECT id,invoice FROM lot WHERE pid=? ORDER BY id DESC LIMIT 1", (r['pid'],)).fetchone()
                if lot:
                    c.execute("UPDATE lot SET qty=qty+?, vazaiet='برگشت فروش' WHERE id=?", (r['qty'], lot['id']))
                    if lot['invoice']:
                        c.execute("UPDATE purchase_voucher SET vazaiet='برگشت از انبار' WHERE invoice=?", (lot['invoice'],))
            c.execute('DELETE FROM accounting WHERE invoice=?', (inv,))
            c.execute('DELETE FROM sale WHERE invoice=?', (inv,))
        self.confirm_and_delete('حواله فروش ' + str(inv), fn)

    def purchase_voucher_actions(self, inv):
        c = conn()
        pend = c.execute("SELECT COUNT(*) FROM lot WHERE invoice=? AND vazaiet IN ('پندینگ','ثبت') AND qty>0", (inv,)).fetchone()[0]

        def details():
            c2 = conn()
            rows = c2.execute("SELECT l.id,l.date,p.code,p.name,l.qty,l.price,l.expiry,l.sale_price,l.seller,l.producer,l.shop_code,l.producer_code,l.vazaiet FROM lot l LEFT JOIN product p ON p.id=l.pid WHERE l.invoice=? ORDER BY l.id", (inv,)).fetchall()
            if not rows:
                p0 = Popup(title=fa('Etela'), content=Label(text=fa('Radifi baraye in havale nist'), font_name='Vazir'), size_hint=(0.85, 0.35))
                p0.open()
                return
            box = BoxLayout(orientation='vertical', spacing=6, padding=8)
            sv = ScrollView()
            inner = BoxLayout(orientation='vertical', spacing=6, size_hint_y=None)
            inner.bind(minimum_height=inner.setter('height'))
            vrow = c2.execute('SELECT paid FROM purchase_voucher WHERE invoice=?', (inv,)).fetchone()
            inner.add_widget(Label(text=fa('Mablagh pardakht shodeh havale'), font_name='Vazir', size_hint_y=None, height=22))
            paid_ti = TextInput(text=str((vrow['paid'] if vrow else 0) or 0), font_name='Vazir', multiline=False, size_hint_y=None, height=42)
            inner.add_widget(paid_ti)
            fields = {}
            for x in rows:
                inner.add_widget(Label(text=fa(str(x['code'] or '') + ' | ' + str(x['name'] or '') + ' | Vaziyat: ' + str(x['vazaiet'] or '')), font_name='Vazir', size_hint_y=None, height=28))
                row_inputs = {}
                for key, label, val in (('date', 'Tarikh', x['date']), ('qty', 'Tedad', x['qty']), ('price', 'Gheymat kharid', x['price']), ('expiry', 'Engheza', x['expiry']), ('sale_price', 'Gheymat foroosh', x['sale_price']), ('seller', 'Forooshande', x['seller']), ('producer', 'Tolidkonande', x['producer']), ('shop_code', 'Kod forushgah', x['shop_code']), ('producer_code', 'Kod tolidkonande', x['producer_code'])):
                    inner.add_widget(Label(text=fa(label), font_name='Vazir', size_hint_y=None, height=22))
                    ti = TextInput(text='' if val is None else str(val), font_name='Vazir', multiline=False, size_hint_y=None, height=42)
                    inner.add_widget(ti)
                    row_inputs[key] = ti
                fields[x['id']] = (row_inputs, x)
            sv.add_widget(inner)
            box.add_widget(sv)
            popup = Popup(title=fa('Jozeeat havale kharid ' + str(inv)), content=box, size_hint=(0.95, 0.85), auto_dismiss=False)
            btnrow = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=48)
            ok = Button(text=fa('Taeed'), font_name='Vazir')
            cancel = Button(text=fa('Enseraf'), font_name='Vazir')

            def confirm(*_):
                vals = {}
                for lid, (ri, old) in fields.items():
                    nq = num(ri['qty'].text)
                    np = num(ri['price'].text)
                    if nq <= 0 or np <= 0:
                        p2 = Popup(title=fa('Etela'), content=Label(text=fa('Tedad ya gheymat kharid namotabar ast'), font_name='Vazir'), size_hint=(0.85, 0.35))
                        p2.open()
                        return
                    vals[lid] = (ri, old, nq, np, num(ri['sale_price'].text))
                with conn() as cc:
                    for lid, (ri, old, nq, np, ns) in vals.items():
                        cc.execute('UPDATE lot SET date=?,qty=?,price=?,expiry=?,sale_price=?,seller=?,producer=?,shop_code=?,producer_code=? WHERE id=?', (ri['date'].text.strip(), nq, np, ri['expiry'].text.strip(), ns, ri['seller'].text.strip(), ri['producer'].text.strip(), ri['shop_code'].text.strip(), ri['producer_code'].text.strip(), lid))
                        dq = nq - (old['qty'] or 0)
                        if abs(dq) > 1e-09:
                            cc.execute('UPDATE product SET stock=stock+? WHERE id=(SELECT pid FROM lot WHERE id=?)', (dq, lid))
                        if (old['vazaiet'] or '') == 'تحویل به انبار' and ns > 0:
                            cc.execute('UPDATE product SET sale_price=? WHERE id=(SELECT pid FROM lot WHERE id=?)', (ns, lid))
                        cc.execute("UPDATE main SET date=?,qty=?,price=?,seller=?,producer=?,expiry=? WHERE kind='purchase' AND source_id=?", (ri['date'].text.strip(), nq, np, ri['seller'].text.strip(), ri['producer'].text.strip(), ri['expiry'].text.strip(), lid))
                    cc.execute('UPDATE purchase_voucher SET paid=? WHERE invoice=?', (num(paid_ti.text), inv))
                    sync_purchase_voucher_vazaiet(cc, inv)
                popup.dismiss()
                p3 = Popup(title=fa('Etela'), content=Label(text=fa('Taghirat havale kharid dar lot sabt shod'), font_name='Vazir'), size_hint=(0.85, 0.35))
                p3.open()
            ok.bind(on_release=confirm)
            cancel.bind(on_release=lambda *_: popup.dismiss())
            btnrow.add_widget(ok)
            btnrow.add_widget(cancel)
            box.add_widget(btnrow)
            popup.open()

        acts = [('Jozeeat havale', details)]
        if pend:
            def set_sale_prices():
                c2 = conn()
                items = []
                for x in c2.execute("SELECT l.id AS lot_id,p.id,p.code,p.name,p.sale_price,l.price AS new_buy FROM lot l JOIN product p ON p.id=l.pid WHERE l.invoice=? AND l.vazaiet IN ('پندینگ','ثبت') AND l.qty>0 ORDER BY l.id", (inv,)):
                    oldrow = c2.execute("SELECT price FROM lot WHERE pid=? AND vazaiet='تحویل به انبار' AND qty>0 ORDER BY id LIMIT 1", (x['id'],)).fetchone()
                    items.append({'lot_id': x['lot_id'], 'id': x['id'], 'code': x['code'], 'name': x['name'], 'sale_price': x['sale_price'], 'old_buy': oldrow['price'] if oldrow else '', 'new_buy': x['new_buy']})
                if not items:
                    popup0 = Popup(title=fa('Etela'), content=Label(text=fa('Ghalam pendingi baraye in havale nist'), font_name='Vazir'), size_hint=(0.85, 0.35))
                    popup0.open()
                    return
                box = BoxLayout(orientation='vertical', spacing=6, padding=8)
                sv = ScrollView()
                inner = BoxLayout(orientation='vertical', spacing=6, size_hint_y=None)
                inner.bind(minimum_height=inner.setter('height'))
                inputs = {}
                for x in items:
                    inner.add_widget(Label(text=fa(str(x['code']) + ' | ' + str(x['name'])), font_name='Vazir', size_hint_y=None, height=26))
                    inner.add_widget(Label(text=fa('Kharid ghabli: ' + str(x['old_buy']) + ' | Kharid jadid: ' + str(x['new_buy']) + ' | Foroosh fel\'i: ' + str(x['sale_price'])), font_name='Vazir', size_hint_y=None, height=26))
                    ti = TextInput(font_name='Vazir', multiline=False, size_hint_y=None, height=42, hint_text=fa('Gheymat foroosh jadid'))
                    inner.add_widget(ti)
                    inputs[x['lot_id']] = ti
                sv.add_widget(inner)
                box.add_widget(sv)
                popup = Popup(title=fa('Sabt gheymat foroosh'), content=box, size_hint=(0.95, 0.8), auto_dismiss=False)
                btnrow = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=48)
                ok = Button(text=fa('Taeed'), font_name='Vazir')
                cancel = Button(text=fa('Enseraf'), font_name='Vazir')
                def confirm(*_):
                    changed = 0
                    with conn() as cc:
                        for lot_id, ti in inputs.items():
                            if ti.text.strip():
                                v = num(ti.text)
                                if v > 0:
                                    cc.execute("UPDATE lot SET sale_price=?,vazaiet='پندینگ' WHERE id=? AND vazaiet IN ('پندینگ','ثبت')", (v, lot_id))
                                    changed += 1
                    popup.dismiss()
                    p2 = Popup(title=fa('Etela'), content=Label(text=fa(str(changed) + ' gheymat foroosh be roz shod'), font_name='Vazir'), size_hint=(0.85, 0.35))
                    p2.open()
                ok.bind(on_release=confirm)
                cancel.bind(on_release=lambda *_: popup.dismiss())
                btnrow.add_widget(ok)
                btnrow.add_widget(cancel)
                box.add_widget(btnrow)
                popup.open()
            acts.append(('Sabt gheymat foroosh', set_sale_prices))

            def send_to_warehouse():
                pending_rows = conn().execute("SELECT l.id,l.pid,l.qty,l.sale_price,p.code,p.name,p.unit,p.min,l.expiry FROM lot l JOIN product p ON p.id=l.pid WHERE l.invoice=? AND l.vazaiet IN ('پندینگ','ثبت') AND l.qty>0 ORDER BY l.id", (inv,)).fetchall()
                if not pending_rows:
                    return
                box = BoxLayout(orientation='vertical', spacing=6, padding=8)
                inner = BoxLayout(orientation='vertical', spacing=4, size_hint_y=None)
                inner.bind(minimum_height=inner.setter('height'))
                choices = {}
                for row in pending_rows:
                    line = BoxLayout(orientation='horizontal', size_hint_y=None, height=42, spacing=6)
                    cb = CheckBox(active=True, size_hint_x=None, width=48)
                    line.add_widget(cb)
                    line.add_widget(Label(text=fa(f"{row['code']} | {row['name']} | Tedad: {row['qty']} | Foroosh: {row['sale_price']}"), font_name='Vazir'))
                    inner.add_widget(line)
                    choices[row['id']] = (cb, row)
                sv = ScrollView(); sv.add_widget(inner); box.add_widget(sv)
                all_info_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=42, spacing=6)
                all_info = CheckBox(active=False, size_hint_x=None, width=48)
                all_info_row.add_widget(all_info)
                all_info_row.add_widget(Label(text=fa('Ersal tamam etelaat (faghat bedoon mojoodi ghabli)'), font_name='Vazir'))
                box.add_widget(all_info_row)
                popup = Popup(title=fa('Beroozresani anbar - entekhab ghalamha'), content=box, size_hint=(0.95, 0.8), auto_dismiss=False)
                buttons = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=48)
                ok = Button(text=fa('Ersal entekhabi'), font_name='Vazir')
                cancel = Button(text=fa('Enseraf'), font_name='Vazir')
                def confirm(*_):
                    selected = [(lid, row) for lid, (cb, row) in choices.items() if cb.active]
                    if not selected:
                        return
                    if any((row['sale_price'] or 0) <= 0 for _, row in selected):
                        p0 = Popup(title=fa('Etela'), content=Label(text=fa('Gheymat foroosh ghalam entekhabi bayad sabt shode bashad'), font_name='Vazir'), size_hint=(0.88, 0.35)); p0.open(); return
                    sent = 0
                    price_updated = 0
                    with conn() as cc:
                        eligibility = {}
                        for lid, row in selected:
                            active = cc.execute("SELECT id FROM lot WHERE pid=? AND vazaiet='تحویل به انبار' AND qty>0 LIMIT 1", (row['pid'],)).fetchone()
                            older_pending = cc.execute("SELECT id FROM lot WHERE pid=? AND vazaiet IN ('پندینگ','ثبت') AND qty>0 AND id<? LIMIT 1", (row['pid'], lid)).fetchone()
                            eligibility[lid] = not active and not older_pending
                        if all_info.active and not all(eligibility.values()):
                            p0 = Popup(title=fa('Etela'), content=Label(text=fa('Ersal tamam etelaat faghat vaghti mojoodi ghabli ya lote ghadimi dar saf vojood nadarad mojaz ast'), font_name='Vazir'), size_hint=(0.9, 0.4)); p0.open(); return
                        for lid, row in selected:
                            cc.execute('UPDATE product SET sale_price=? WHERE id=?', (row['sale_price'], row['pid']))
                            price_updated += 1
                            if eligibility[lid]:
                                if all_info.active:
                                    cc.execute('UPDATE product SET name=?,unit=?,min=?,expiry=? WHERE id=?', (row['name'], row['unit'], row['min'], row['expiry'], row['pid']))
                                cc.execute("UPDATE lot SET vazaiet='تحویل به انبار' WHERE id=? AND vazaiet IN ('پندینگ','ثبت')", (lid,))
                                sent += 1
                        sync_purchase_voucher_vazaiet(cc, inv)
                    popup.dismiss()
                    p0 = Popup(title=fa('Etela'), content=Label(text=fa(f'{price_updated} gheymat be rooz shod | {sent} ghalam be anbar ersal shod | baghi dar saf mand.'), font_name='Vazir'), size_hint=(0.9, 0.4)); p0.open()
                ok.bind(on_release=confirm); cancel.bind(on_release=lambda *_: popup.dismiss())
                buttons.add_widget(ok); buttons.add_widget(cancel); box.add_widget(buttons); popup.open()
            acts.append(('Beroozresani anbar', send_to_warehouse))
        acts.append(('Hozf Havale Kharid', lambda: self.delete_purchase_invoice(inv)))
        def purchase_excel():
            rows = [('Havale', 'Tarikh', 'Kod kala', 'Nam kala', 'Tedad', 'Gheymat kharid', 'Gheymat foroosh', 'Vaziyat')] + [tuple(r) for r in conn().execute("SELECT COALESCE(l.invoice,''),l.date,p.code,p.name,l.qty,l.price,l.sale_price,COALESCE(l.vazaiet,'') FROM lot l LEFT JOIN product p ON p.id=l.pid WHERE l.invoice=? ORDER BY l.id", (inv,))]
            self.export_to_excel(rows, 'havale_kharid_' + str(inv))
        acts.append(('Khoruji Excel Havale Kharid', purchase_excel))
        return acts

    def sale_voucher_actions(self, inv):
        def details():
            c = conn()
            rows = c.execute('SELECT s.date,p.code,p.name,p.unit,s.qty,s.sale_price,s.discount,s.qty*s.sale_price-s.discount,s.buyer,s.seller,s.producer,s.paid FROM sale s JOIN product p ON p.id=s.pid WHERE s.invoice=? ORDER BY s.id', (inv,)).fetchall()
            box = BoxLayout(orientation='vertical', spacing=6, padding=8)
            sv = ScrollView()
            inner = BoxLayout(orientation='vertical', spacing=6, size_hint_y=None)
            inner.bind(minimum_height=inner.setter('height'))
            rws = [tuple(r) for r in rows]
            inner.add_widget(self._grid_table(rws, self._col_widths(rws), None, 0))
            if not rws:
                inner.add_widget(Label(text='---', font_name='Vazir', size_hint_y=None, height=34))
            inner.add_widget(Label(text=fa('Mablagh daryafti havale'), font_name='Vazir', size_hint_y=None, height=22))
            rec_ti = TextInput(text=str(c.execute('SELECT COALESCE(SUM(paid),0) FROM sale WHERE invoice=?', (inv,)).fetchone()[0]), font_name='Vazir', multiline=False, size_hint_y=None, height=42)
            inner.add_widget(rec_ti)
            sv.add_widget(inner)
            box.add_widget(sv)
            popup = Popup(title=fa('Jozeeat havale ' + str(inv)), content=box, size_hint=(0.95, 0.85), auto_dismiss=False)
            btnrow = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=48)
            ok = Button(text=fa('Taeed'), font_name='Vazir')
            cancel = Button(text=fa('Enseraf'), font_name='Vazir')
            def confirm(*_):
                val = num(rec_ti.text)
                with conn() as cc:
                    first = cc.execute('SELECT MIN(id) FROM sale WHERE invoice=?', (inv,)).fetchone()[0]
                    cc.execute('UPDATE sale SET paid=0 WHERE invoice=?', (inv,))
                    cc.execute('UPDATE sale SET paid=? WHERE id=?', (val, first))
                    cc.execute('UPDATE accounting SET paid=?, remaining=main_table_total-? WHERE sale_id=?', (val, val, first))
                popup.dismiss()
            ok.bind(on_release=confirm)
            cancel.bind(on_release=lambda *_: popup.dismiss())
            btnrow.add_widget(ok)
            btnrow.add_widget(cancel)
            box.add_widget(btnrow)
            popup.open()
        def sale_excel():
            rows = [('Tarikh', 'Kod kala', 'Nam kala', 'Vahed', 'Tedad', 'Gheymat foroosh', 'Takhfif', 'Mablagh radif', 'Kharidar', 'Forooshande', 'Tolidkonande', 'Pardakht')] + [tuple(r) for r in conn().execute('SELECT s.date,p.code,p.name,p.unit,s.qty,s.sale_price,s.discount,s.qty*s.sale_price-s.discount,COALESCE(s.buyer,""),COALESCE(s.seller,""),COALESCE(s.producer,""),s.paid FROM sale s JOIN product p ON p.id=s.pid WHERE s.invoice=? ORDER BY s.id', (inv,))]
            self.export_to_excel(rows, 'havale_foroosh_' + str(inv))
        return [('Jozeeat havale', details), ('Hozf Havale Foroosh', lambda: self.delete_sale_invoice(inv)), ('Khoruji Excel Havale Foroosh', sale_excel)]

    def btn(self, text):
        b = Button(text=fa(text), font_name='Vazir', size_hint_y=None, height=50)
        return b

    def page(self, form_lay, buttons, rows_fn):
        page = BoxLayout(orientation='vertical')
        sv = ScrollView()
        sv.add_widget(form_lay)
        page.add_widget(sv)
        holder = BoxLayout(orientation='vertical')
        page.add_widget(holder)
        lst = self.listing(rows_fn())
        holder.add_widget(lst)

        def make(fn):
            def press(*_):
                fn()
                if holder.children:
                    holder.remove_widget(holder.children[0])
                holder.add_widget(self.listing(rows_fn()))
            return press
        for txt, fn in buttons:
            b = self.btn(txt)
            b.bind(on_release=make(fn))
            page.add_widget(b)
        return page

    def purchase_form_page(self):
        header_form, hi = self.form([('invoice', 'Shomare havale (ekhtiari)'), ('shop_code', 'Kod forushgah *'), ('producer_code', 'Kod tolidkonande *'), ('date', 'Tarikh kharid *'), ('seller', 'Taminkonande'), ('producer', 'Tolidkonande'), ('paid', 'Mablagh pardakht shodeh'), ('sale_price', 'Gheymat foroosh')])
        form, ii = self.form([('code', 'Kod/Barcode kala *'), ('name', 'Nam kala'), ('unit', 'Vahed'), ('min', 'Hadeaghal mojoodi'), ('expiry', 'Tarikh engheza'), ('buy', 'Gheymat kharid *'), ('qty', 'Tedad kharid *')])
        i = {**hi, **ii}
        i['date'].text = datetime.date.today().isoformat()

        def fill_from_shop(*_):
            sc = i['shop_code'].text.strip()
            if sc and not i['code'].text.strip():
                i['code'].text = sc
        i['shop_code'].bind(text=fill_from_shop)
        msg = Label(text='', font_name='Vazir', size_hint_y=None, height=30)

        def do_save():
            if not i['shop_code'].text.strip():
                msg.text = fa('Kod forushgah ra vared konid')
                i['shop_code'].focus = True
                return
            if not i['producer_code'].text.strip():
                msg.text = fa('Kod tolidkonande ra vared konid')
                i['producer_code'].focus = True
                return
            if not i['date'].text.strip():
                msg.text = fa('Tarikh kharid ra vared konid')
                i['date'].focus = True
                return
            code = i['code'].text.strip()
            if not code:
                msg.text = fa('Kod kala ra vared konid')
                i['code'].focus = True
                return
            buy_price = parse_price(i['buy'].text)
            if is_exit(i['buy'].text):
                msg.text = fa('Az vorood gheymat kharid kharej shodid')
                i['buy'].text = ''
                i['buy'].focus = True
                return
            if buy_price is None:
                msg.text = fa(invalid_msg('Gheymat kharid') + ' | ' + BUY_PRICE_REQUIRED_MSG)
                i['buy'].focus = True
                return
            if is_exit(i['qty'].text) or is_exit(i['sale_price'].text):
                msg.text = fa('Az in voroodi kharej shodid')
                i['qty'].text = ''
                i['sale_price'].text = ''
                i['qty'].focus = True
                return
            qty_check = num(i['qty'].text)
            if qty_check <= 0:
                msg.text = fa(invalid_msg('Tedad kharid'))
                i['qty'].focus = True
                return
            paid_in = num(i['paid'].text)
            if i['paid'].text.strip() and paid_in < 0:
                msg.text = fa(invalid_msg('Mablagh pardakht shodeh'))
                i['paid'].focus = True
                return
            sale_price = num(i['sale_price'].text)
            if i['sale_price'].text.strip() and sale_price <= 0:
                msg.text = fa(invalid_msg('Gheymat foroosh'))
                i['sale_price'].focus = True
                return
            qty = num(i['qty'].text)
            with conn() as c:
                today = datetime.date.today().isoformat()
                inv = i['invoice'].text.strip()
                if not inv:
                    n = (c.execute("SELECT COUNT(DISTINCT invoice) FROM lot WHERE invoice LIKE 'PUR-%'").fetchone()[0] or 0) + 1
                    inv = f'PUR-{n:06d}'
                    while c.execute('SELECT 1 FROM purchase_voucher WHERE invoice=?', (inv,)).fetchone():
                        n += 1
                        inv = f'PUR-{n:06d}'
                c.execute("INSERT OR IGNORE INTO purchase_voucher(invoice,date,vazaiet,seller,producer,shop_code,producer_code,created_at) VALUES(?,?,'ثبت',?,?,?,?,?)", (inv, i['date'].text.strip() or today, i['seller'].text.strip(), i['producer'].text.strip(), i['shop_code'].text.strip(), i['producer_code'].text.strip(), datetime.datetime.now().isoformat(timespec='seconds')))
                p = c.execute('SELECT * FROM product WHERE code=?', (code,)).fetchone()
                prev_stock = p['stock'] if p else 0
                if p:
                    pid = p['id']
                    has_queue = c.execute("SELECT 1 FROM lot WHERE pid=? AND vazaiet IN ('تحویل به انبار','پندینگ','ثبت') AND qty>0 LIMIT 1", (pid,)).fetchone() is not None
                    lot_vazaiet = 'پندینگ' if (sale_price > 0 and not has_queue) else 'ثبت'
                    c.execute('INSERT INTO lot(pid,date,qty,price,expiry,vazaiet,invoice,seller,producer,shop_code,producer_code,sale_price) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)', (pid, i['date'].text.strip() or today, qty, buy_price, i['expiry'].text, lot_vazaiet, inv, i['seller'].text, i['producer'].text, i['shop_code'].text.strip(), i['producer_code'].text.strip(), sale_price))
                    c.execute('UPDATE product SET name=?,unit=?,min=?,stock=stock+? WHERE id=?', (i['name'].text or p['name'], i['unit'].text or p['unit'] or 'Adad', num(i['min'].text) or p['min'], qty, pid))
                    if not active_lot_stock(c, pid):
                        promote_lot(c, pid)
                else:
                    pid = c.execute('INSERT INTO product(code,name,unit,stock,min,expiry,sale_price) VALUES(?,?,?,?,?,?,?)', (code, i['name'].text, i['unit'].text or 'Adad', qty, num(i['min'].text), i['expiry'].text, sale_price)).lastrowid
                    lot_vazaiet = 'پندینگ' if sale_price > 0 else 'ثبت'
                    c.execute("INSERT INTO lot(pid,date,qty,price,expiry,vazaiet,invoice,seller,producer,shop_code,producer_code,sale_price) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (pid, i['date'].text.strip() or today, qty, buy_price, i['expiry'].text, lot_vazaiet, inv, i['seller'].text, i['producer'].text, i['shop_code'].text.strip(), i['producer_code'].text.strip(), sale_price))
                if p:
                    has_pending = c.execute("SELECT 1 FROM lot WHERE pid=? AND vazaiet IN ('پندینگ','ثبت') AND qty>0 LIMIT 1", (pid,)).fetchone() is not None
                else:
                    has_pending = False
                if not has_pending:
                    if sale_price > 0:
                        c.execute('UPDATE product SET sale_price=? WHERE id=?', (sale_price, pid))
                c.execute("UPDATE purchase_voucher SET date=?,seller=COALESCE(NULLIF(?,''),seller),producer=COALESCE(NULLIF(?,''),producer),shop_code=COALESCE(NULLIF(?,''),shop_code),producer_code=COALESCE(NULLIF(?,''),producer_code),paid=COALESCE(NULLIF(?,''),paid) WHERE invoice=?", (i['date'].text.strip() or today, i['seller'].text.strip(), i['producer'].text.strip(), i['shop_code'].text.strip(), i['producer_code'].text.strip(), paid_in if i['paid'].text.strip() else '', inv))
                sync_purchase_voucher_vazaiet(c, inv)
                write_daily_purchase_invoice(inv, today, i['seller'].text, i['producer'].text, [(code, i['name'].text or (p['name'] if p else ''), i['unit'].text or 'Adad', qty, buy_price, i['expiry'].text)], paid=paid_in)
            for key, field in i.items():
                if key not in ('invoice', 'date', 'shop_code', 'producer_code', 'seller', 'producer'):
                    field.text = ''
            i['invoice'].text = inv
            msg.text = fa(f'Ghalam be havale ezafeh shod | Mablagh radif: {qty * buy_price} | Havale: ' + inv + ' | baraye ghalam badi hamin shomare ra negah darid')

        def save():
            popup = Popup(title=fa('Taeed sabt'), content=Label(text=fa('Aya motmaen hastid?'), font_name='Vazir'), size_hint=(0.85, 0.35), auto_dismiss=False)
            buttons = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=48)
            yes = Button(text=fa('Bale'), font_name='Vazir')
            no = Button(text=fa('Na'), font_name='Vazir')
            yes.on_release = lambda *_: (popup.dismiss(), do_save())
            no.on_release = lambda *_: popup.dismiss()
            buttons.add_widget(yes)
            buttons.add_widget(no)
            popup.content = BoxLayout(orientation='vertical', spacing=10)
            popup.content.add_widget(Label(text=fa('Aya motmaen hastid?'), font_name='Vazir'))
            popup.content.add_widget(buttons)
            popup.open()

        save_btn = self.btn('Sabt kala va kharid / Vorood be anbar')
        save_btn.bind(on_release=lambda *_: save())
        tabs = TabbedPanel(do_default_tab=False)
        tab_fixed = TabbedPanelItem(text=fa('Sargh havale (sabet)'))
        sv_fixed = ScrollView(); sv_fixed.add_widget(header_form); tab_fixed.add_widget(sv_fixed); tabs.add_widget(tab_fixed)
        tab_items = TabbedPanelItem(text=fa('Ghalam kala (moteghayyer)'))
        sv_items = ScrollView(); sv_items.add_widget(form); tab_items.add_widget(sv_items); tabs.add_widget(tab_items)
        page = BoxLayout(orientation='vertical')
        page.add_widget(tabs); page.add_widget(msg); page.add_widget(save_btn)
        return page

    def purchase_tab(self):
        page = BoxLayout(orientation='vertical')
        bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=48, spacing=2)
        body = BoxLayout(orientation='vertical')
        page.add_widget(bar)
        page.add_widget(body)

        def select(builder):
            body.clear_widgets()
            w = builder()
            w.size_hint_y = 1
            body.add_widget(w)

        for title, builder in (('Havale kharid', self.purchase_voucher_view), ('Jadval kharid', self.purchase_table_view), ('Sabt kharid', self.purchase_form_page)):
            b = Button(text=fa(title), font_name='Vazir')
            b.bind(on_release=lambda *_, bb=builder: select(bb))
            bar.add_widget(b)
        select(self.purchase_form_page)
        return page

    def purchase_table_view(self):
        rows = [('Havale', 'Tarikh', 'Kod forushgah', 'Kod tolidkonande', 'Kod kala', 'Nam kala', 'Tedad', 'Hadeaghal mojoodi', 'Gheymat kharid', 'Gheymat foroosh', 'Vaziyat')] + [tuple(r) for r in conn().execute("SELECT COALESCE(l.invoice,''),l.date,COALESCE(l.shop_code,''),COALESCE(l.producer_code,''),p.code,p.name,l.qty,p.min,l.price,l.sale_price,COALESCE(l.vazaiet,'تحویل به انبار') FROM lot l JOIN product p ON p.id=l.pid ORDER BY l.id DESC LIMIT 100")]
        return self.listing(rows, 'jadval_kharid')

    def purchase_voucher_view(self):
        hheader = ('Kod havale', 'Tarikh', 'Kod tolidkonande', 'Mablagh kol kharid', 'Mablagh pardakht shodeh', 'Mandeh bedehi', 'Vaziyat')
        hdata = [tuple(r) for r in conn().execute("SELECT l.invoice,COALESCE(v.date,MAX(l.date)),COALESCE(v.producer_code,MAX(l.producer_code),''),COALESCE(SUM(l.qty*l.price),0),COALESCE(v.paid,0),COALESCE(SUM(l.qty*l.price),0)-COALESCE(v.paid,0),COALESCE(v.vazaiet,'ثبت') FROM lot l LEFT JOIN purchase_voucher v ON v.invoice=l.invoice WHERE l.invoice IS NOT NULL AND l.invoice<>'' GROUP BY l.invoice ORDER BY MAX(l.id) DESC LIMIT 100")]
        return self.voucher_list(hheader, hdata, lambda r: self.purchase_voucher_actions(r[0]))

    def sale_form_page(self):
        form, i = self.form([('buyer', 'Nam kharidar *'), ('seller', 'Nam forooshande'), ('producer', 'Nam tolidkonande'), ('paid', 'Mablagh daryafti'), ('payment_method', 'Nahveh pardakht')])
        rowform, r = self.form([('name', 'Nam kala'), ('code', 'Kod/Barcode kala'), ('qty', 'Tedad *'), ('sale_price', 'Gheymat foroosh'), ('discount', 'Takhfif kol in radif')])
        info = Label(text=fa('Nam ya kod kala ra vared konid; saghie fieldha az jadval anbar khande mishavad'), font_name='Vazir', size_hint_y=None, height=58)
        rowform.add_widget(info)
        buttons_holder = {}

        def find_product(*_):
            code = r['code'].text.strip()
            name = r['name'].text.strip()
            if name:
                row = conn().execute('SELECT * FROM product WHERE name=?', (name,)).fetchone()
                if row:
                    return row
            if code:
                return conn().execute('SELECT * FROM product WHERE code=?', (code,)).fetchone()
            return None

        def show_product(*_):
            code = r['code'].text.strip()
            name = r['name'].text.strip()
            if not code and not name:
                info.text = fa('Nam ya kod kala ra vared konid; saghie fieldha az jadval anbar khande mishavad')
                return
            row = find_product()
            if not row:
                info.text = fa('Kala peyda nashod')
                return
            # fill the other identifier from anbar table
            if not code and row['code']:
                r['code'].text = row['code']
            if not name and row['name']:
                r['name'].text = row['name']
            active_qty = active_lot_stock(conn(), row['id'])
            info.text = fa(f"Nam: {row['name'] or '-'} | Vahed: {row['unit'] or 'Adad'} | Mojoodi faal: {active_qty} | Mojoodi kol: {total_lot_stock(conn(), row['id'])} | Hadeaghal: {row['min']} | Engheza: {row['expiry'] or '-'} | Gheymat foroosh: {row['sale_price']}")
        r['code'].bind(text=show_product)
        r['name'].bind(text=show_product)

        def add_row():
            code = r['code'].text.strip()
            qty = num(r['qty'].text)
            if is_exit(r['qty'].text) or is_exit(r['sale_price'].text):
                buttons_holder['msg'].text = fa('Az in voroodi kharej shodid')
                r['qty'].text = ''
                r['sale_price'].text = ''
                r['qty'].focus = True
                return
            if qty <= 0:
                buttons_holder['msg'].text = fa(invalid_msg('Tedad foroosh'))
                r['qty'].focus = True
                return
            p = find_product()
            if not p:
                buttons_holder['msg'].text = fa('Kala peyda nashod; nam ya kod ra dobare vared konid')
                r['code'].focus = True
                return
            if r['sale_price'].text.strip() and num(r['sale_price'].text) <= 0:
                buttons_holder['msg'].text = fa(invalid_msg('Gheymat foroosh'))
                r['sale_price'].focus = True
                return
            price = num(r['sale_price'].text) or p['sale_price']
            if price <= 0:
                buttons_holder['msg'].text = fa(invalid_msg('Gheymat foroosh'))
                r['sale_price'].focus = True
                return
            self.cart.append(dict(pid=p['id'], code=p['code'] or code, name=p['name'], unit=p['unit'] or 'Adad', mojoodi=total_lot_stock(conn(), p['id']), expiry=p['expiry'] or '-', qty=qty, price=price, discount=num(r['discount'].text)))
            row_total = qty * price - num(r['discount'].text)
            havale_total = sum((x['qty'] * x['price'] - x['discount'] for x in self.cart))
            buttons_holder['msg'].text = fa(f"Be havale ezafeh shod: {code} | Mablagh radif: {row_total} | Jam havale: {havale_total}")
            r['code'].text = ''
            r['qty'].text = ''
            r['sale_price'].text = ''
            r['discount'].text = ''
            r['code'].focus = True

        def commit():
            if not self.cart:
                return
            paid = num(i['paid'].text)
            if i['paid'].text.strip() and paid < 0:
                buttons_holder['msg'].text = fa(invalid_msg('Mablagh daryafti'))
                i['paid'].focus = True
                return
            need = {}
            for it in self.cart:
                need[it['pid']] = need.get(it['pid'], 0) + it['qty']
            inv_rows = []
            try:
                with conn() as c:
                    for pid, q in need.items():
                        p = c.execute('SELECT stock,code FROM product WHERE id=?', (pid,)).fetchone()
                        if not p or p['stock'] <= 1e-09:
                            buttons_holder['msg'].text = fa('Mojoodi nadarad: ' + (p['code'] if p else str(pid)))
                            r['code'].focus = True
                            return
                        active_qty = active_lot_stock(c, pid)
                        pending_qty = c.execute("SELECT COALESCE(SUM(qty),0) FROM lot WHERE pid=? AND vazaiet IN ('پندینگ','ثبت')", (pid,)).fetchone()[0]
                        lot_qty = active_qty + pending_qty
                        if abs(p['stock'] - lot_qty) > 1e-09:
                            buttons_holder['msg'].text = fa(f"Mojoodi kol ba majmooe mahmoolehha yeksan nist | Product: {p['stock']} | Lot: {lot_qty} | Kala: {p['code']}")
                            r['code'].focus = True
                            return
                        if active_qty + 1e-09 < q and pending_qty <= 1e-09:
                            buttons_holder['msg'].text = fa(f"Mojoodi faal kafi nist va mahmooleh dar enteza vojood nadarad | Faal: {active_qty} | Kol: {p['stock']} | Kala: {p['code']}")
                            r['code'].focus = True
                            return
                        if p['stock'] + 1e-09 < q or lot_qty + 1e-09 < q:
                            buttons_holder['msg'].text = fa(f"Mojoodi kafi nist | Faal: {active_qty} | Kol: {p['stock']} | Darkhast: {q} | Kala: {p['code']}")
                            r['code'].focus = True
                            return
                    n = (c.execute('SELECT COUNT(DISTINCT invoice) FROM sale').fetchone()[0] or 0) + 1
                    inv = f'INV-{n:06d}'
                    today = datetime.date.today().isoformat()
                    for it in self.cart:
                        parts = consume_lots(c, it['pid'], it['qty'])
                        grouped = []
                        for unit_cost, part_qty in parts:
                            match = next((g for g in grouped if abs(g[0] - unit_cost) <= 1e-09), None)
                            if match:
                                match[1] += part_qty
                            else:
                                grouped.append([unit_cost, part_qty])
                        discount_left = it['discount']
                        for part_index, (unit_cost, part_qty) in enumerate(grouped):
                            part_discount = discount_left if part_index == len(grouped) - 1 else it['discount'] * part_qty / it['qty']
                            discount_left -= part_discount
                            c.execute('INSERT INTO sale(invoice,date,pid,qty,buyer,seller,producer,sale_price,discount,paid) VALUES(?,?,?,?,?,?,?,?,?,?)', (inv, today, it['pid'], part_qty, i['buyer'].text, i['seller'].text, i['producer'].text, it['price'], part_discount, 0))
                            inv_rows.append((it['code'], it['name'], it.get('unit', 'Adad'), part_qty, it['price'], part_discount, unit_cost))
                        c.execute('UPDATE product SET stock=stock-? WHERE id=?', (it['qty'], it['pid']))
                        promote_lot(c, it['pid'])
                    if paid:
                        first = c.execute('SELECT MIN(id) FROM sale WHERE invoice=?', (inv,)).fetchone()[0]
                        c.execute('UPDATE sale SET paid=? WHERE id=?', (paid, first))
                    invoice_total = sum((x[3] * x[4] - x[5] for x in inv_rows))
                    _sale_st = 'بسته' if (invoice_total > 0 and paid >= invoice_total - 1e-09) else ('صدور فاکتور' if paid > 0 else 'تأیید')
                    c.execute("UPDATE sale SET vazaiet=? WHERE invoice=?", (_sale_st, inv))
                    sale_rows = c.execute('SELECT * FROM sale WHERE invoice=? ORDER BY id', (inv,)).fetchall()
                    for sale_row, _inv_row in zip(sale_rows, inv_rows):
                        line_total = sale_row['qty'] * sale_row['sale_price'] - sale_row['discount']
                        line_profit = line_total - sale_row['qty'] * _inv_row[6]
                        _inv_st = 'بسته' if (invoice_total > 0 and paid >= invoice_total - 1e-09) else ('در انتظار تسویه' if paid > 0 else 'ثبت')
                        c.execute('INSERT INTO accounting(sale_id,invoice,date,pid,qty,buyer,seller,producer,sale_price,discount,paid,payment_method,main_table_total,profit,remaining,vazaiet) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (sale_row['id'], sale_row['invoice'], sale_row['date'], sale_row['pid'], sale_row['qty'], sale_row['buyer'], sale_row['seller'], sale_row['producer'], sale_row['sale_price'], sale_row['discount'], sale_row['paid'], i['payment_method'].text.strip() or 'نامشخص', invoice_total, line_profit, invoice_total-paid, _inv_st))
                    write_daily_invoice(inv, today, i['buyer'].text, i['seller'].text, i['producer'].text, paid, inv_rows, received=paid)
            except (ValueError, sqlite3.Error) as exc:
                buttons_holder['msg'].text = fa('Sabt foroosh anjam nashod: ' + str(exc))
                return
            self.cart = []
            for _f in i.values():
                _f.text = ''
            for _f in r.values():
                _f.text = ''
            inv_total = sum((x[3] * x[4] - x[5] for x in inv_rows))
            buttons_holder['msg'].text = fa('Havale ' + inv + ' sabt shod | Jam: ' + str(inv_total))
        page = BoxLayout(orientation='vertical')
        sv = ScrollView()
        sv.add_widget(form)
        page.add_widget(sv)
        sv = ScrollView()
        sv.add_widget(rowform)
        page.add_widget(sv)
        msg = Label(text='', font_name='Vazir', size_hint_y=None, height=30)
        buttons_holder['msg'] = msg
        page.add_widget(msg)
        holder = BoxLayout(orientation='vertical')
        page.add_widget(holder)
        def build_rows():
            out = []
            if self.cart:
                out += [('--- Jadval havale jari ---',)]
                out += [('Kod', 'Kala', 'Vahed', 'Tedad', 'Gheymat vahed', 'Takhfif', 'Mablagh radif')]
                out += [(x['code'], x['name'], x.get('unit', 'Adad'), x['qty'], x['price'], x['discount'], x['qty'] * x['price'] - x['discount']) for x in self.cart]
                out += [('Jam havale:', sum((x['qty'] * x['price'] - x['discount'] for x in self.cart)))]
            else:
                out += [('--- Kala haye mojood ---',)]
                out += [('Kod', 'Kala', 'Vahed', 'Mojoodi faal', 'Mojoodi kol', 'Hadeaghal', 'Engheza', 'Gheymat foroosh')]
                out += [tuple(x) for x in conn().execute("SELECT p.code,p.name,p.unit,COALESCE((SELECT SUM(l.qty) FROM lot l WHERE l.pid=p.id AND l.vazaiet='تحویل به انبار'),0),p.stock,p.min,p.expiry FROM product p ORDER BY p.name")]
            out += [('--- Jadval foroosh (mesl jadval kharid) ---',)]
            out += [('Havale', 'Tarikh', 'Kod kala', 'Nam kala', 'Vahed', 'Tedad foroosh', 'Gheymat foroosh', 'Gheymat kharid', 'Takhfif', 'Mablagh radif', 'Mojoodi kol')]
            out += [tuple(x) for x in conn().execute('SELECT s.invoice,s.date,p.code,p.name,p.unit,s.qty,s.sale_price,CASE WHEN s.qty>0 AND a.profit IS NOT NULL THEN (s.qty*s.sale_price-s.discount-a.profit)/s.qty ELSE \'\' END AS price,s.discount,s.qty*s.sale_price-s.discount,p.stock FROM sale s JOIN product p ON p.id=s.pid LEFT JOIN accounting a ON a.sale_id=s.id ORDER BY s.id DESC LIMIT 50')]
            return out
        rows = build_rows
        lst = self.listing(rows())
        holder.add_widget(lst)

        def refresh():
            if holder.children:
                holder.remove_widget(holder.children[0])
            holder.add_widget(self.listing(rows()))
        for txt, fn in [('Afzoodan radif be havale', add_row), ('Sabt nahaei havale / Factor', commit)]:
            b = self.btn(txt)

            def make(fn=fn):

                def press(*_):
                    fn()
                    refresh()
                return press
            b.bind(on_release=make())
            page.add_widget(b)
        return page

    def sale_table_view(self):
        rows = [('Havale', 'Tarikh', 'Kod kala', 'Nam kala', 'Vahed', 'Tedad foroosh', 'Gheymat foroosh', 'Takhfif', 'Mablagh radif', 'Kharidar', 'Forooshande', 'Tolidkonande')] + [tuple(r) for r in conn().execute('SELECT s.invoice,s.date,p.code,p.name,p.unit,s.qty,s.sale_price,s.discount,s.qty*s.sale_price-s.discount,COALESCE(s.buyer,\'\'),COALESCE(s.seller,\'\'),COALESCE(s.producer,\'\') FROM sale s JOIN product p ON p.id=s.pid ORDER BY s.id DESC LIMIT 200')]
        return self.listing(rows, 'jadval_foroosh')

    def sale_voucher_view(self):
        header = ('Kod havale', 'Tarikh', 'Kharidar', 'Mablagh kol foroosh', 'Mablagh daryafti', 'Mandeh bestankari', 'Vaziyat')
        data = [tuple(r) for r in conn().execute("SELECT invoice,COALESCE(MAX(date),''),COALESCE(MAX(buyer),''),COALESCE(SUM(qty*sale_price-discount),0),COALESCE(SUM(paid),0),COALESCE(SUM(qty*sale_price-discount),0)-COALESCE(SUM(paid),0),COALESCE(MAX(vazaiet),'ثبت') FROM sale GROUP BY invoice ORDER BY MAX(id) DESC LIMIT 100")]
        return self.voucher_list(header, data, lambda r: self.sale_voucher_actions(r[0]))

    def sale_tab(self):
        page = BoxLayout(orientation='vertical')
        bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=48, spacing=2)
        body = BoxLayout(orientation='vertical')
        page.add_widget(bar)
        page.add_widget(body)

        def select(builder):
            body.clear_widgets()
            w = builder()
            w.size_hint_y = 1
            body.add_widget(w)

        for title, builder in (('Havale foroosh', self.sale_voucher_view), ('Jadval foroosh', self.sale_table_view), ('Sabt foroosh', self.sale_form_page)):
            b = Button(text=fa(title), font_name='Vazir')
            b.bind(on_release=lambda *_, bb=builder: select(bb))
            bar.add_widget(b)
        select(self.sale_form_page)
        return page

    def main_table(self):
        hdr = [('Jadval Markazi (Main Table)',), ('Noe | Havale | Tarikh | Kod | Kala | Vahed | Tedad | Gheymat kharid | Gheymat foroosh | Takhfif | Pardakht | Kharidar | Forooshande | Tolidkonande | Engheza | Vaziyat',)]
        data = [tuple(r) for r in conn().execute("SELECT CASE kind WHEN 'purchase' THEN 'Kharid' ELSE 'Foroosh' END,COALESCE(invoice,''),date,COALESCE(code,pid),COALESCE(name,''),COALESCE(unit,''),qty,COALESCE(price,''),COALESCE(sale_price,''),discount,paid,COALESCE(buyer,''),COALESCE(seller,''),COALESCE(producer,''),COALESCE(expiry,''),COALESCE(vazaiet,'ثبت') FROM main ORDER BY id DESC LIMIT 200")]
        return hdr + data

    def stocktake_page(self):
        form, i = self.form([('code', 'Kod/Barcode kala'), ('counted', 'Tedad shomaresh shodeh'), ('pin', 'Pin modir')])
        msg = Label(text='', font_name='Vazir', size_hint_y=None, height=30)

        def cur_aid(c):
            if self.aid is None:
                self.aid = c.execute("INSERT INTO audit(date,vazaiet) VALUES(?,'open')", (datetime.date.today().isoformat(),)).lastrowid
            return self.aid

        def do_count(col):

            def f():
                p = conn().execute('SELECT * FROM product WHERE code=?', (i['code'].text.strip(),)).fetchone()
                if not p:
                    msg.text = fa('Kala peyda nashod')
                    return
                with conn() as c:
                    aid = cur_aid(c)
                    row = c.execute('SELECT system FROM count WHERE aid=? AND pid=?', (aid, p['id'])).fetchone()
                    if row:
                        c.execute(f'UPDATE count SET {col}=? WHERE aid=? AND pid=?', (num(i['counted'].text), aid, p['id']))
                    else:
                        c.execute(f'INSERT INTO count(aid,pid,system,{col}) VALUES(?,?,?,?)', (aid, p['id'], p['stock'], num(i['counted'].text)))
                msg.text = fa('Shomaresh sabt shod (bedoon taghir mojoodi)')
                i['counted'].text = ''
            return f

        def build_file():
            if self.aid is None:
                return
            with conn() as c:
                for r in c.execute('SELECT pid,system,c3 FROM count WHERE aid=? AND c3 IS NOT NULL AND c3<>system', (self.aid,)):
                    c.execute("INSERT OR REPLACE INTO discrepancy(aid,pid,physical,vazaiet) VALUES(?,?,?,'pending')", (self.aid, r['pid'], r['c3']))
            msg.text = fa('Parvandeh moghayerat sakhte shod')

        def apply_one():
            if i['pin'].text.strip() != MANAGER_PIN:
                msg.text = fa('Pin modir eshtebah ast')
                return
            p = conn().execute('SELECT * FROM product WHERE code=?', (i['code'].text.strip(),)).fetchone()
            if not p or self.aid is None:
                return
            with conn() as c:
                d = c.execute("SELECT physical FROM discrepancy WHERE aid=? AND pid=? AND vazaiet='pending'", (self.aid, p['id'])).fetchone()
                if d:
                    c.execute('UPDATE product SET stock=? WHERE id=?', (d['physical'], p['id']))
                    c.execute("UPDATE discrepancy SET vazaiet='applied' WHERE aid=? AND pid=?", (self.aid, p['id']))
            msg.text = fa('Moghayerat in kala emal shod')
            i['pin'].text = ''
            i['code'].text = ''
            i['counted'].text = ''

        def reject_one():
            if i['pin'].text.strip() != MANAGER_PIN:
                msg.text = fa('Pin modir eshtebah ast')
                return
            p = conn().execute('SELECT * FROM product WHERE code=?', (i['code'].text.strip(),)).fetchone()
            if p and self.aid is not None:
                with conn() as c:
                    c.execute("UPDATE discrepancy SET vazaiet='rejected' WHERE aid=? AND pid=?", (self.aid, p['id']))
            msg.text = fa('Moghayerat in kala rad shod')
            i['pin'].text = ''
            i['code'].text = ''
            i['counted'].text = ''

        def start_new():
            self.aid = None
            with conn() as c:
                cur_aid(c)
            msg.text = fa('Jalaseh jadid shoro shod')
        main_rows = lambda: [('--- Anbar / Shomaresh ---',)]
        rows = lambda: main_rows() + [('System | Shomaresh1 | Shomaresh2 | Shomaresh3',)] + [tuple(r) for r in conn().execute('SELECT p.code,p.name,c.system,c.c1,c.c2,c.c3 FROM count c JOIN product p ON p.id=c.pid WHERE c.aid=? ORDER BY p.name', (self.aid or -1,))] + [('Moghayeratha: Kod | System | Fiziki | Vaziyat',)] + [tuple(r) for r in conn().execute('SELECT p.code,c.system,d.physical,d.vazaiet FROM discrepancy d JOIN count c ON c.aid=d.aid AND c.pid=d.pid JOIN product p ON p.id=d.pid WHERE d.aid=? ORDER BY p.name', (self.aid or -1,))]
        page = self.page(form, [('Shoro jalaseh jadid', start_new), ('Sabt shomaresh 1', do_count('c1')), ('Sabt shomaresh 2', do_count('c2')), ('Sabt shomaresh 3', do_count('c3')), ('Sakht parvandeh moghayerat', build_file), ('Emal moghayerat in kala (Modir)', apply_one), ('Rad moghayerat in kala (Modir)', reject_one)], rows)
        page.add_widget(msg)
        return page

    def warehouse_doc_page(self, vazaiet, title):
        hdr = [('Havale | Tarikh | Kod | Kala | Tedad | Vaziyat',)]
        rows = hdr + [tuple(r) for r in conn().execute("SELECT COALESCE(l.invoice,''),l.date,p.code,p.name,l.qty,l.vazaiet FROM lot l JOIN product p ON p.id=l.pid WHERE l.vazaiet=? ORDER BY l.id DESC LIMIT 200", (vazaiet,))]
        page = BoxLayout(orientation='vertical')
        page.add_widget(Label(text=fa(title), font_name='Vazir', size_hint_y=None, height=36))
        page.add_widget(self.listing(rows, 'sanad_anbar_' + vazaiet))
        if vazaiet == 'منقضی':
            eb = Button(text=fa('Ejraye Enqaza va Odat be Sherkat'), font_name='Vazir', size_hint_y=None, height=52)
            def run_expire(*_):
                with conn() as cc:
                    n = expire_lots(cc)
                Popup(title=fa('Enqaza'), content=Label(text=fa(f'{n} ghalam monqazi va odat shod'), font_name='Vazir'), size_hint=(0.85, 0.4)).open()
            eb.bind(on_release=run_expire)
            page.add_widget(eb)
        return page

    def warehouse_docs_page(self):
        page = BoxLayout(orientation='vertical')
        bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=48, spacing=2)
        body = BoxLayout(orientation='vertical')
        page.add_widget(bar); page.add_widget(body)
        def select(builder):
            body.clear_widgets(); w = builder(); w.size_hint_y = 1; body.add_widget(w)
        docs = [('Monqazi', 'منقضی', 'وثیقه منقضی'), ('Bazyaft', 'بازیافت', 'بازیافت'), ('Enhdam', 'انهدام', 'انهدام')]
        # عنوان برگ‌ها فینگلیش (مثل بقیه برنامه)؛ وضعیت ذخیره‌شده فارسی است
        doc_defs = [('Monqazi', 'منقضی'), ('Bazyaft', 'بازیافت'), ('Enhdam', 'انهدام')]
        for t, v in doc_defs:
            b = Button(text=fa(t), font_name='Vazir')
            b.bind(on_release=lambda *_, vv=v, tt=t: select(lambda: self.warehouse_doc_page(vv, tt)))
            bar.add_widget(b)
        select(lambda: self.warehouse_doc_page('منقضی', 'Monqazi'))
        return page

    def stocktake_tab(self):
        page = BoxLayout(orientation='vertical')
        bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=48, spacing=2)
        body = BoxLayout(orientation='vertical')
        page.add_widget(bar); page.add_widget(body)
        def select(builder):
            body.clear_widgets(); w = builder(); w.size_hint_y = 1; body.add_widget(w)
        for title, builder in (('Jadval Anbar', lambda: self.listing(self.main_table(), 'jadval_anbar')), ('Anbargardani', self.stocktake_page), ('Sanad Anbar', self.warehouse_docs_page)):
            b = Button(text=fa(title), font_name='Vazir')
            b.bind(on_release=lambda *_, bb=builder: select(bb))
            bar.add_widget(b)
        select(lambda: self.listing(self.main_table(), 'jadval_anbar'))
        return page

    def accounting_tab(self):
        page = BoxLayout(orientation='vertical')
        sv = ScrollView(do_scroll_x=True, do_scroll_y=True)
        content = BoxLayout(orientation='vertical', spacing=6, padding=4, size_hint=(None, None))
        content.bind(minimum_height=content.setter('height'), minimum_width=content.setter('width'))
        customer_rows = conn().execute("""
            SELECT COALESCE(NULLIF(TRIM(buyer),''),'Namashkhas'),
                   COUNT(DISTINCT invoice), COALESCE(SUM(qty),0)
            FROM accounting GROUP BY COALESCE(NULLIF(TRIM(buyer),''),'Namashkhas')
            ORDER BY 1
        """).fetchall()
        producer_rows = conn().execute("""
            SELECT COALESCE(NULLIF(TRIM(producer),''),'Namashkhas'),
                   COUNT(DISTINCT invoice), COALESCE(SUM(qty),0)
            FROM accounting GROUP BY COALESCE(NULLIF(TRIM(producer),''),'Namashkhas')
            ORDER BY 1
        """).fetchall()
        seller_rows = conn().execute("""
            SELECT COALESCE(NULLIF(TRIM(seller),''),'Namashkhas'),
                   COUNT(DISTINCT invoice),
                   COALESCE(SUM(qty*sale_price-discount),0),
                   COALESCE(SUM(paid),0),
                   COALESCE(SUM(remaining),0),
                   COALESCE(SUM(profit),0)
            FROM accounting
            GROUP BY COALESCE(NULLIF(TRIM(seller),''),'Namashkhas')
            ORDER BY 1
        """).fetchall()
        totals = conn().execute('SELECT COALESCE(SUM(qty*sale_price-discount),0), COALESCE(SUM(paid),0), COALESCE(SUM(remaining),0), COALESCE(SUM(profit),0) FROM accounting').fetchone()
        blocks = [
            ('--- Moshtari ---', [('Moshtari', 'Tedad Factor', 'Majmooe Tedad')] + [tuple(r) for r in customer_rows], 220),
            ('--- Tolidkonande ---', [('Tolidkonande', 'Tedad Factor', 'Majmooe Tedad')] + [tuple(r) for r in producer_rows], 220),
            (f'Kol Foroosh: {totals[0]} | Kol Pardakht: {totals[1]} | Mandeh: {totals[2]} | Sood: {totals[3]}', [('Forooshande', 'Tedad Factor', 'Mablagh Foroosh', 'Pardakht', 'Mandeh', 'Sood')] + [tuple(r) for r in seller_rows], 320),
        ]
        for title, rows, h in blocks:
            content.add_widget(Label(text=title, font_name='Vazir', size_hint=(None, None), height=32, width=max(700, len(title) * 11)))
            lst = self.listing(rows)
            lst.size_hint_y = None
            lst.height = h
            content.add_widget(lst)
        sv.add_widget(content)
        page.add_widget(sv)
        return page
if __name__ == '__main__':
    try:
        print('[ShopAccounting] Starting...', flush=True)
        load_persian_font()
        app = ShopMobileApp()
        app.run()
        print('[ShopAccounting] Exited normally.', flush=True)
    except SystemExit:
        raise
    except BaseException as _exc:
        _log_crash(_exc)
        try:
            from kivy.uix.popup import Popup as _Popup
            from kivy.uix.label import Label as _Label
            _msg = f'Error:\n{_exc!r}\n\nSee crash_log.txt next to main.py'
            _Popup(title='ShopAccounting crashed', content=_Label(text=_msg), size_hint=(0.9, 0.5)).open()
        except Exception:
            pass
        _sys.exit(1)