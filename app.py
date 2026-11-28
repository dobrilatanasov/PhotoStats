"""Photo Stats - read-only photo metadata dashboard. Nothing in the scanned folder is ever modified."""
import os, sys, json, threading, subprocess, tempfile, time, webbrowser, socket, shutil
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

def res(p):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, p)

RAW = {'.cr2','.cr3','.crw','.nef','.nrw','.arw','.srf','.sr2','.raf','.orf','.rw2','.dng','.pef','.srw','.3fr','.erf','.kdc','.mrw','.x3f','.iiq','.rwl','.gpr'}
JPG = {'.jpg','.jpeg','.jpe'}
OTHER = {'.heic','.heif','.tif','.tiff','.png'}
TAGS = ['Make','Model','LensModel','Lens','LensID','FocalLength','FocalLengthIn35mmFormat','FocalLength35efl','FNumber',
        'ExposureTime','ISO','ExposureProgram','MeteringMode','Flash','WhiteBalance','ExposureCompensation',
        'DateTimeOriginal','CreateDate','ImageWidth','ImageHeight','ExifImageWidth','ExifImageHeight','Orientation',
        'SerialNumber','InternalSerialNumber','ShutterCount','ImageCount','FileSize']
NO_WIN = 0x08000000 if os.name == 'nt' else 0
STATE = {'status': 'idle', 'done': 0, 'total': 0, 'msg': '', 'records': [], 'folder': '', 'engine': '', 'error': ''}
PING = [0.0, False]

def find_exiftool():
    for c in (res('exiftool/exiftool.exe'), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'exiftool', 'exiftool.exe')):
        if os.path.exists(c): return c
    return shutil.which('exiftool')

EXIFTOOL = find_exiftool()

def read_exiftool(paths):
    """READ-ONLY: exiftool is invoked with -json and never with any write option."""
    with tempfile.NamedTemporaryFile('w', suffix='.args', delete=False, encoding='utf-8') as f:
        f.write('-json\n-n\n-m\n-charset\nfilename=UTF8\n')
        for t in TAGS: f.write('-%s\n' % t)
        for p in paths: f.write(p + '\n')
        af = f.name
    try:
        out = subprocess.run([EXIFTOOL, '-@', af], capture_output=True, creationflags=NO_WIN, timeout=600).stdout
        data = json.loads(out.decode('utf-8', 'replace') or '[]')
    except Exception:
        data = []
    finally:
        try: os.remove(af)
        except OSError: pass
    return {os.path.normcase(os.path.normpath(d.get('SourceFile', ''))): d for d in data}

def read_exifread(p):
    try:
        import exifread
        with open(p, 'rb') as f: tags = exifread.process_file(f, details=False)
    except Exception:
        return {}
    def n(k):
        t = tags.get(k)
        if t is None: return None
        try:
            v = t.values[0] if isinstance(t.values, list) else t.values
            return float(v.num) / float(v.den) if hasattr(v, 'num') and v.den else float(v)
        except Exception: return None
    def s(k):
        t = tags.get(k); return str(t).strip() if t is not None else None
    prog = (s('EXIF ExposureProgram') or '').lower()
    pm = 1 if prog == 'manual' else 3 if 'aperture' in prog else 4 if 'shutter' in prog else 2 if 'program' in prog else None
    met = (s('EXIF MeteringMode') or '').lower()
    mm = {'average': 1, 'centerweightedaverage': 2, 'spot': 3, 'multispot': 4, 'pattern': 5, 'partial': 6}.get(met.replace(' ', '').replace('-', ''))
    fl = s('EXIF Flash') or ''
    return {'Make': s('Image Make'), 'Model': s('Image Model'), 'LensModel': s('EXIF LensModel'), 'FocalLength': n('EXIF FocalLength'),
            'FocalLengthIn35mmFormat': n('EXIF FocalLengthIn35mmFilm'), 'FNumber': n('EXIF FNumber'), 'ExposureTime': n('EXIF ExposureTime'),
            'ISO': n('EXIF ISOSpeedRatings'), 'ExposureProgram': pm, 'MeteringMode': mm,
            'Flash': (1 if 'fired' in fl.lower() and 'not' not in fl.lower() else 0) if fl else None,
            'ExposureCompensation': n('EXIF ExposureBiasValue'), 'DateTimeOriginal': s('EXIF DateTimeOriginal'),
            'ImageWidth': n('EXIF ExifImageWidth'), 'ImageHeight': n('EXIF ExifImageLength'), 'SerialNumber': s('EXIF BodySerialNumber')}

def num(v):
    try: return float(v) if v not in (None, '', 'undef') else None
    except (TypeError, ValueError): return None

def camera_name(make, model):
    make, model = (make or '').strip(), (model or '').strip()
    if not model: return make or 'Unknown camera'
    first = make.split()[0].lower() if make else ''
    if first and model.lower().startswith(first): return model
    if first in ('nikon', 'canon', 'sony', 'fujifilm', 'olympus', 'panasonic', 'pentax', 'leica', 'hasselblad', 'ricoh', 'apple', 'google'):
        return make.split()[0].title() + ' ' + model
    return (make + ' ' + model).strip()

def make_rec(root, p, d, size):
    rel = os.path.relpath(os.path.dirname(p), root)
    stem, ext = os.path.splitext(os.path.basename(p)); e = ext.lower()
    d = d or {}
    t = d.get('DateTimeOriginal') or d.get('CreateDate') or ''
    t = str(t)[:19]
    iso_t = None
    if len(t) == 19 and t[4] == ':' and not t.startswith('0000'): iso_t = t[:10].replace(':', '-') + 'T' + t[11:]
    lens = d.get('LensModel') or d.get('Lens') or d.get('LensID')
    lens = str(lens).strip() if lens not in (None, '') and not isinstance(lens, (int, float)) else None
    fl35 = num(d.get('FocalLengthIn35mmFormat')) or num(d.get('FocalLength35efl'))
    w = num(d.get('ImageWidth') or d.get('ExifImageWidth')); h = num(d.get('ImageHeight') or d.get('ExifImageHeight'))
    flash = d.get('Flash')
    return {'d': rel, 's': stem, 'e': e.lstrip('.'), 't': 'raw' if e in RAW else 'jpg' if e in JPG else 'other',
            'cam': camera_name(d.get('Make'), d.get('Model')) if (d.get('Make') or d.get('Model')) else None, 'lens': lens,
            'fl': num(d.get('FocalLength')), 'fl35': fl35, 'ap': num(d.get('FNumber')), 'ss': num(d.get('ExposureTime')),
            'iso': num(d.get('ISO')), 'prog': num(d.get('ExposureProgram')), 'met': num(d.get('MeteringMode')),
            'flash': (int(num(flash) or 0) & 1) if flash is not None else None, 'ec': num(d.get('ExposureCompensation')),
            'wb': num(d.get('WhiteBalance')), 'dt': iso_t, 'mp': round(w * h / 1e6, 1) if w and h else None,
            'land': (w >= h) if w and h else None, 'ser': str(d.get('SerialNumber') or d.get('InternalSerialNumber') or '') or None,
            'sc': num(d.get('ShutterCount') or d.get('ImageCount')), 'size': num(d.get('FileSize')) or size}

def cache_path():
    base = os.environ.get('APPDATA') or os.path.expanduser('~/.cache')
    os.makedirs(os.path.join(base, 'PhotoStats'), exist_ok=True)
    return os.path.join(base, 'PhotoStats', 'cache.json')

def scan(folder, sub):
    S = STATE
    S.update(status='listing', done=0, total=0, records=[], folder=folder, msg='Listing files…', error='',
             engine='ExifTool' if EXIFTOOL else 'Built-in reader (limited RAW support)')
    try:
        exts = RAW | JPG | OTHER; files = []
        if sub:
            for r, _, fs in os.walk(folder):
                files += [os.path.join(r, f) for f in fs if os.path.splitext(f)[1].lower() in exts]
        else:
            files = [os.path.join(folder, f) for f in os.listdir(folder)
                     if os.path.isfile(os.path.join(folder, f)) and os.path.splitext(f)[1].lower() in exts]
        S['total'] = len(files)
        try:
            with open(cache_path(), encoding='utf-8') as f: cache = json.load(f)
        except Exception: cache = {}
        recs, todo = [], []
        for p in files:
            try: st = os.stat(p)
            except OSError: continue
            c = cache.get(p)
            if c and c[0] == st.st_mtime and c[1] == st.st_size: recs.append(c[2])
            else: todo.append((p, st))
        S['done'] = len(recs); S['status'] = 'reading'; S['msg'] = 'Reading metadata…'
        step = 100
        for i in range(0, len(todo), step):
            chunk = todo[i:i + step]
            data = read_exiftool([p for p, _ in chunk]) if EXIFTOOL else {}
            for p, st in chunk:
                d = data.get(os.path.normcase(os.path.normpath(p))) if EXIFTOOL else read_exifread(p)
                r = make_rec(folder, p, d, st.st_size); recs.append(r); cache[p] = [st.st_mtime, st.st_size, r]
            S['done'] += len(chunk)
        try:
            with open(cache_path(), 'w', encoding='utf-8') as f: json.dump(cache, f)
        except Exception: pass
        S['records'] = recs; S['status'] = 'done'
    except Exception as ex:
        S['status'] = 'error'; S['error'] = str(ex)

def pick_folder():
    try:
        import tkinter as tk
        from tkinter import filedialog
        r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True)
        d = filedialog.askdirectory(title='Choose your photo folder'); r.destroy()
        return d
    except Exception as ex:
        log('pick_folder failed: %r' % ex); return ''

def log(m):
    try:
        with open(os.path.join(os.path.dirname(cache_path()), 'log.txt'), 'a', encoding='utf-8') as f: f.write(time.strftime('%F %T ') + m + '\n')
    except Exception: pass

class Api:
    def pick(self):
        import webview
        try:
            kind = getattr(getattr(webview, 'FileDialog', None), 'FOLDER', None) or webview.FOLDER_DIALOG
            r = webview.windows[0].create_file_dialog(kind)
            return r[0] if r else ''
        except Exception as ex:
            log('native pick failed: %r' % ex); return pick_folder()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, ctype='application/json', code=200):
        if isinstance(body, (dict, list)): body = json.dumps(body)
        if isinstance(body, str): body = body.encode('utf-8')
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        try: self._get()
        except Exception as ex:
            log('request failed %s: %r' % (self.path, ex))
            try: self.send({'error': str(ex)}, code=500)
            except Exception: pass
    def _get(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == '/api/ping': PING[0] = time.time(); PING[1] = True; return self.send({'ok': 1})
        if u.path == '/api/pick': return self.send({'path': pick_folder()})
        if u.path == '/api/scan':
            path = q.get('path', [''])[0]
            if not os.path.isdir(path): return self.send({'error': 'Folder not found'})
            if STATE['status'] in ('listing', 'reading'): return self.send({'error': 'Scan already running'})
            threading.Thread(target=scan, args=(path, q.get('sub', ['1'])[0] == '1'), daemon=True).start()
            return self.send({'ok': 1})
        if u.path == '/api/progress':
            return self.send({k: STATE[k] for k in ('status', 'done', 'total', 'msg', 'engine', 'error', 'folder')})
        if u.path == '/api/result': return self.send({'records': STATE['records'], 'folder': STATE['folder'], 'engine': STATE['engine']})
        f = 'index.html' if u.path == '/' else u.path.lstrip('/')
        fp = os.path.normpath(os.path.join(res('web'), f))
        if fp.startswith(os.path.normpath(res('web'))) and os.path.isfile(fp):
            ct = 'text/html; charset=utf-8' if f.endswith('.html') else 'application/javascript'
            with open(fp, 'rb') as fh: return self.send(fh.read(), ct)
        self.send('Not found', 'text/plain', 404)

def main():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = ThreadingHTTPServer(('127.0.0.1', port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = 'http://127.0.0.1:%d/' % port
    try:
        import webview
        webview.create_window('Photo Stats', url, js_api=Api(), width=1500, height=950, min_size=(1100, 700), background_color='#0a0d14')
        webview.start()
    except Exception as ex:
        log('webview unavailable: %r' % ex)
        webbrowser.open(url)
        PING[0] = time.time()
        while not PING[1] or time.time() - PING[0] < 20: time.sleep(1)  # exit when browser tab closes
    os._exit(0)

if __name__ == '__main__': main()
