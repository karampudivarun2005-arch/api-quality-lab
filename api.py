"""In-memory task tracker used as a REST API test target (Python standard library)."""
import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

STATUSES = ("pending", "in_progress", "done")
MAX_BODY = 8192


class TaskStore:
    """Isolate state per server, and protect changes across HTTP worker threads."""

    def __init__(self):
        self.tasks = {}
        self.next_id = 1
        self.lock = threading.Lock()

    def create(self, fields):
        with self.lock:
            task = {"id": self.next_id, **fields}
            self.tasks[self.next_id] = task
            self.next_id += 1
            return task.copy()

    def get(self, task_id):
        with self.lock:
            task = self.tasks.get(task_id)
            return task.copy() if task else None

    def list(self):
        with self.lock:
            return [self.tasks[key].copy() for key in sorted(self.tasks)]

    def update(self, task_id, fields):
        with self.lock:
            if task_id not in self.tasks:
                return None
            self.tasks[task_id].update(fields)
            return self.tasks[task_id].copy()

    def delete(self, task_id):
        with self.lock:
            return self.tasks.pop(task_id, None) is not None


class APIError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def validate(data, partial=False):
    if not isinstance(data, dict):
        raise APIError(400, "JSON body must be an object")
    if data.keys() - {"title", "status"}:
        raise APIError(400, "Only title and status are accepted")
    if partial and not data:
        raise APIError(400, "At least one field is required")
    result = {}
    if "title" in data or not partial:
        title = data.get("title")
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100:
            raise APIError(400, "title must contain 1 to 100 characters")
        result["title"] = title.strip()
    if "status" in data or not partial:
        status = data.get("status", "pending")
        if status not in STATUSES:
            raise APIError(400, "status must be pending, in_progress or done")
        result["status"] = status
    return result


def make_server(host="127.0.0.1", port=8000, *, quiet=False):
    store = TaskStore()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            if not quiet:
                super().log_message(fmt, *args)

        def respond(self, status, payload=None, **headers):
            body = b"" if payload is None else json.dumps(payload).encode("utf-8")
            self.send_response(status)
            if payload is not None:
                self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def read_json(self):
            if self.headers.get_content_type() != "application/json":
                raise APIError(415, "Content-Type must be application/json")
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                raise APIError(400, "Invalid Content-Length")
            if length < 1:
                raise APIError(400, "JSON body is required")
            if length > MAX_BODY:
                raise APIError(413, "Request body is too large")
            try:
                return json.loads(self.rfile.read(length))
            except (json.JSONDecodeError, UnicodeDecodeError):
                raise APIError(400, "Invalid JSON")

        def route(self, method):
            path = urlsplit(self.path).path.rstrip("/") or "/"
            if path == "/health":
                if method != "GET":
                    self.respond(405, {"error": "Method not allowed"}, Allow="GET")
                    return
                self.respond(200, {"status": "ok"})
                return
            if path == "/tasks":
                if method == "GET":
                    self.respond(200, {"tasks": store.list()})
                elif method == "POST":
                    task = store.create(validate(self.read_json()))
                    self.respond(201, task, Location=f"/tasks/{task['id']}")
                else:
                    self.respond(405, {"error": "Method not allowed"}, Allow="GET, POST")
                return
            parts = path.split("/")
            if len(parts) != 3 or parts[1] != "tasks" or not parts[2].isascii() or not parts[2].isdigit() or len(parts[2]) > 12:
                raise APIError(404, "Route not found")
            task_id = int(parts[2])
            if method == "GET":
                task = store.get(task_id)
                if task is None:
                    raise APIError(404, "Task not found")
                self.respond(200, task)
            elif method == "PATCH":
                task = store.update(task_id, validate(self.read_json(), partial=True))
                if task is None:
                    raise APIError(404, "Task not found")
                self.respond(200, task)
            elif method == "DELETE":
                if not store.delete(task_id):
                    raise APIError(404, "Task not found")
                self.respond(204)
            else:
                self.respond(405, {"error": "Method not allowed"}, Allow="GET, PATCH, DELETE")

        def dispatch(self):
            try:
                self.route("GET" if self.command == "HEAD" else self.command)
            except APIError as exc:
                self.respond(exc.status, {"error": str(exc)})

        do_GET = do_POST = do_PATCH = do_DELETE = do_PUT = do_HEAD = do_OPTIONS = dispatch

    return ThreadingHTTPServer((host, port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    with make_server(host=args.host, port=args.port) as server:
        print(f"Task API listening on http://{args.host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
