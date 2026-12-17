from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import time

stamp = str(time.time_ns())

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        ok = self.path in ('/sample', '/healthz')
        body = b'harbor\n' if ok else b'missing\n'
        self.send_response(200 if ok else 404)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Started', stamp)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass

httpd = HTTPServer((os.getenv('HOST', '0.0.0.0'), int(os.getenv('PORT', '8080'))), Handler)
print(httpd.server_port, flush=True)
httpd.serve_forever()
