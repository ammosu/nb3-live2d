"""本機接收頁面 POST 的檔案（錄影、截圖），存到指定資料夾。只聽 127.0.0.1。
用法: python3 -I recv_server.py <port> <out_dir>   頁面: fetch('http://127.0.0.1:<port>/<檔名>', {method:'POST', body: blob})"""
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1:8795")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_POST(self):
        name = Path(self.path.strip("/")).name or "upload.bin"
        n = int(self.headers.get("Content-Length", 0))
        (OUT / name).write_bytes(self.rfile.read(n))
        self.send_response(200); self._cors(); self.end_headers()
        self.wfile.write(f"saved {name} {n}".encode())


HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
