"""Ephemeral local read-only HTTP server for auditing 3D scenes that load .glb assets via fetch."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread


class _QuietHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
    }

    def log_message(self, format, *args):  # noqa: A002
        pass


@contextmanager
def serve_workspace(root: Path, scene: Path):
    """Serve `root` on 127.0.0.1 with an ephemeral port and yield the scene HTTP URL."""
    root_resolved = root.resolve()
    scene_resolved = scene.resolve()
    rel = scene_resolved.relative_to(root_resolved).as_posix()
    handler = partial(_QuietHandler, directory=str(root_resolved))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        yield f"http://{host}:{port}/{rel}"
    finally:
        server.shutdown()
        server.server_close()
