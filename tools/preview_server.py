"""Serve a finished site folder (the gh-pages checkout) for testing before GitHub has deployed it:
    python3 tools/preview_server.py <site_dir> <port> [<cache_dir>]
Text, models and wasm go out gzipped (compressed once, kept in <cache_dir>), and every file has an ETag, so a
reload fetches only what changed. Binds to 127.0.0.1; dotfiles are not served."""
import gzip, hashlib, http.server, mimetypes, os, sys, tempfile, urllib.parse
ROOT = os.path.realpath(sys.argv[1]); PORT = int(sys.argv[2])
CACHE = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else tempfile.mkdtemp(prefix='nk-preview-')
os.makedirs(CACHE, exist_ok=True)
ZIP = {'.js', '.mjs', '.css', '.html', '.json', '.svg', '.glb', '.vrm', '.wasm', '.onnx', '.txt'}
for ext, kind in {'.js': 'text/javascript', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary',
                  '.webp': 'image/webp', '.m4a': 'audio/mp4', '.json': 'application/json'}.items():
    mimetypes.add_type(kind, ext)


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def send(self, body):
        rel = urllib.parse.unquote(self.path.split('?')[0].split('#')[0]).lstrip('/')
        p = os.path.realpath(os.path.join(ROOT, rel))
        if os.path.isdir(p):
            p = os.path.join(p, 'index.html')
        hidden = any(part.startswith('.') for part in os.path.relpath(p, ROOT).split(os.sep))
        if hidden or not os.path.isfile(p):
            self.send_response(404); self.send_header('Content-Length', '0'); self.end_headers(); return
        st = os.stat(p); ext = os.path.splitext(p)[1].lower()
        tag = hashlib.md5(f'{p}:{st.st_mtime_ns}:{st.st_size}'.encode()).hexdigest()
        zipped = ext in ZIP and st.st_size > 1024 and 'gzip' in self.headers.get('Accept-Encoding', '')
        etag = f'"{tag}{"-gz" if zipped else ""}"'
        if etag in self.headers.get('If-None-Match', ''):
            self.send_response(304); self.send_header('ETag', etag); self.end_headers(); return
        f = p
        if zipped:
            f = os.path.join(CACHE, tag + '.gz')
            if not os.path.exists(f):
                fd, tmp = tempfile.mkstemp(dir=CACHE)
                with os.fdopen(fd, 'wb') as out, open(p, 'rb') as src:
                    out.write(gzip.compress(src.read(), 6))
                os.replace(tmp, f)
        with open(f, 'rb') as src:
            self.send_response(200)
            self.send_header('Content-Type', mimetypes.guess_type(p)[0] or 'application/octet-stream')
            self.send_header('Content-Length', str(os.fstat(src.fileno()).st_size))
            if zipped:
                self.send_header('Content-Encoding', 'gzip')
            self.send_header('Vary', 'Accept-Encoding')
            self.send_header('ETag', etag); self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            while body and (chunk := src.read(1 << 16)):
                self.wfile.write(chunk)

    def do_GET(self): self.send(True)
    def do_HEAD(self): self.send(False)
    def log_message(self, *a): pass


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    def handle_error(self, request, client_address): pass  # a browser that closed the connection


Server(('127.0.0.1', PORT), H).serve_forever()
