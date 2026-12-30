"""Makes the example pictures: serves the drawing page and saves what it draws."""
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent / "dummies/web/img"


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a):
        super().__init__(*a, directory=str(HERE))

    def log_message(self, *a):
        pass

    def do_POST(self):
        name, data = self.path.split("?")[-1], self.rfile.read(int(self.headers["Content-Length"]))
        ok = re.fullmatch(r"\w+", name) and data[:4] == b"RIFF"
        if ok:
            (OUT / f"{name}.webp").write_bytes(data)
        self.send_response(200 if ok else 400)
        self.send_header("Content-Length", "0")
        self.end_headers()


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
print(f"Open http://127.0.0.1:{port}/render_examples.html in Chrome or Edge, wait for DONE, then press Ctrl+C.", flush=True)
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
