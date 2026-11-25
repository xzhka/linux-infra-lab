import logging
from http.server import BaseHTTPRequestHandler, HTTPServer

logging.basicConfig(filename="/var/log/myapp/app.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
requests_total = 0

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global requests_total
        requests_total += 1
        ctype = "text/plain"
        if self.path == "/health":
            body = b"ok\n"
        elif self.path == "/metrics":
            ctype = "text/plain; version=0.0.4"
            body = ("# TYPE myapp_requests_total counter\n"
                    f"myapp_requests_total {requests_total}\n").encode()
        else:
            body = b"hello from myapp\n"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        logging.info("GET %s 200", self.path)

    def log_message(self, *args):
        pass

logging.info("web app starting on 127.0.0.1:8080")
HTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
