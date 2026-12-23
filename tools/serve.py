# -*- coding: utf-8 -*-
"""Local static server for preview: python tools/serve.py [port]"""
import http.server
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8767
handler = http.server.SimpleHTTPRequestHandler


class Quiet(handler):
    def log_message(self, fmt, *args):
        pass


print(f"Serving {ROOT} at http://127.0.0.1:{port}/", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", port), Quiet).serve_forever()
