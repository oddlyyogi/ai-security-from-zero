import http.server
from pathlib import Path

PORT = 9439
HERE = Path(__file__).parent
LOG = HERE / "requests.log"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE / "pages", **kwargs)

    def do_GET(self):
        # Every request path lands here: this log is the stolen data.
        with LOG.open("a") as f:
            f.write(f"GET {self.path}\n")
        super().do_GET()


if __name__ == "__main__":
    server = http.server.HTTPServer(("127.0.0.1", PORT), Handler)
    print(f"attacker site on http://127.0.0.1:{PORT}", flush=True)
    server.serve_forever()
