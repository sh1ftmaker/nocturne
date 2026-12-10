"""Serve the live web/ folder with another folder laid over it, so a land can be previewed without
touching the live demo:  python3 tools/overlay_server.py <overlay_dir> <port>
A file that exists under <overlay_dir> (same relative path as under web/) wins; everything else comes from web/."""
import http.server, os, sys
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
OVER = os.path.abspath(sys.argv[1]); PORT = int(sys.argv[2])
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        rel = path.split('?')[0].split('#')[0].lstrip('/')
        p = os.path.join(OVER, rel)
        return p if rel and os.path.isfile(p) else os.path.join(WEB, rel)
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
