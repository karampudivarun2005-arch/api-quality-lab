"""Black-box tests over real HTTP, isolated by a fresh server for every test."""
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from api import make_server


class TaskAPITests(unittest.TestCase):
    def setUp(self):
        self.server = make_server(port=0, quiet=True)
        self.thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
        )
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.addCleanup(self.stop_server)

    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(self, method, path, body=None, *, raw=None, content_type="application/json"):
        data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
        headers = {"Content-Type": content_type} if data is not None else {}
        req = Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            response = urlopen(req, timeout=2)
        except HTTPError as exc:
            response = exc
        with response:
            content = response.read()
            return response.status, response.headers, json.loads(content) if content else None

    def create(self, title="Write smoke tests"):
        status, headers, result = self.request("POST", "/tasks", {"title": title})
        self.assertEqual(status, 201)
        self.assertEqual(headers["Location"], f"/tasks/{result['id']}")
        return result

    def assert_error(self, actual, code, message=None):
        status, headers, body = actual
        self.assertEqual(status, code)
        self.assertEqual(headers.get_content_type(), "application/json")
        self.assertIsInstance(body["error"], str)
        if message is not None:
            self.assertEqual(body["error"], message)

    def test_health(self):
        status, headers, body = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get_content_type(), "application/json")
        self.assertEqual(body, {"status": "ok"})

    def test_empty_list(self):
        self.assertEqual(self.request("GET", "/tasks")[2], {"tasks": []})

    def test_create_uses_default_status_and_location_header(self):
        task = self.create("  Test checkout  ")
        self.assertEqual(task, {"id": 1, "title": "Test checkout", "status": "pending"})

    def test_create_with_status(self):
        status, _, task = self.request("POST", "/tasks", {"title": "Fix bug", "status": "done"})
        self.assertEqual(status, 201)
        self.assertEqual(task["status"], "done")

    def test_retrieve_created_task(self):
        task = self.create()
        status, _, body = self.request("GET", f"/tasks/{task['id']}")
        self.assertEqual((status, body), (200, task))

    def test_list_contains_unique_tasks(self):
        one = self.create("Create scenarios")
        two = self.create("Review failures")
        self.assertNotEqual(one["id"], two["id"])
        status, _, body = self.request("GET", "/tasks")
        self.assertEqual((status, body["tasks"]), (200, [one, two]))

    def test_patch_preserves_unchanged_fields(self):
        one = self.create("Verify response")
        status, _, body = self.request("PATCH", "/tasks/1", {"status": "in_progress"})
        self.assertEqual((status, body), (200, {**one, "status": "in_progress"}))
        self.assertEqual(self.request("GET", "/tasks/1")[2], body)

    def test_delete_returns_empty_204_and_removes_task(self):
        self.create()
        self.assertEqual(self.request("DELETE", "/tasks/1")[::2], (204, None))
        self.assert_error(self.request("GET", "/tasks/1"), 404, "Task not found")
        self.assertEqual(self.request("GET", "/tasks")[2], {"tasks": []})

    def test_missing_title(self):
        self.assert_error(self.request("POST", "/tasks", {"status": "done"}), 400)

    def test_empty_title(self):
        self.assert_error(self.request("POST", "/tasks", {"title": "   "}), 400)

    def test_title_boundary(self):
        self.assertEqual(len(self.create("a" * 100)["title"]), 100)
        self.assert_error(self.request("POST", "/tasks", {"title": "a" * 101}), 400)

    def test_non_string_title(self):
        self.assert_error(self.request("POST", "/tasks", {"title": 123}), 400)

    def test_invalid_status(self):
        self.assert_error(self.request("POST", "/tasks", {"title": "A", "status": "unknown"}), 400)

    def test_unknown_field(self):
        self.assert_error(self.request("POST", "/tasks", {"title": "A", "id": 999}), 400)

    def test_list_body_not_object(self):
        self.assert_error(self.request("POST", "/tasks", ["wrong"]), 400)

    def test_malformed_json(self):
        self.assert_error(self.request("POST", "/tasks", raw=b'{"title":'), 400, "Invalid JSON")

    def test_unsupported_content_type(self):
        self.assert_error(self.request("POST", "/tasks", raw=b"text", content_type="text/plain"), 415)

    def test_oversize_body(self):
        self.assert_error(self.request("POST", "/tasks", {"title": "x" * 8192}), 413)

    def test_empty_patch_is_rejected(self):
        self.create()
        self.assert_error(self.request("PATCH", "/tasks/1", {}), 400)

    def test_invalid_patch_does_not_change_task(self):
        before = self.create()
        self.assert_error(self.request("PATCH", "/tasks/1", {"status": "bad"}), 400)
        self.assertEqual(self.request("GET", "/tasks/1")[2], before)

    def test_nonexistent_task_operations(self):
        for method, body in [("GET", None), ("DELETE", None), ("PATCH", {"status": "done"})]:
            with self.subTest(method=method):
                self.assert_error(self.request(method, "/tasks/999", body), 404, "Task not found")

    def test_unknown_route(self):
        self.assert_error(self.request("GET", "/unknown"), 404, "Route not found")

    def test_disallowed_method(self):
        result = self.request("PUT", "/tasks", {"title": "A"})
        self.assert_error(result, 405, "Method not allowed")
        self.assertEqual(result[1]["Allow"], "GET, POST")


if __name__ == "__main__":
    unittest.main()
