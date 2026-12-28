"""Servidor local com a API de chat no formato OpenAI. Só existe nos testes: exercita o cliente HTTP de verdade."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from conftest import good_result


class FakeAI:
    def __init__(self):
        self.requests, self.script = [], None
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append({"headers": dict(self.headers), **body})
                code, msg = (outer.script or outer.default)(body)
                out = json.dumps(msg if code != 200 else {"choices": [{"message": msg, "finish_reason": "tool_calls" if msg.get("tool_calls") else "stop"}],
                                                          "usage": {"prompt_tokens": 1000, "completion_tokens": 500}}).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    @staticmethod
    def criteria(body):
        user = next(m["content"] for m in body["messages"] if m["role"] == "user")
        return json.loads(user[user.index("{"):])["tarefa"]["criterios_de_aceitacao"]

    def default(self, body):
        """Primeiro consulta o projeto; depois entrega o resultado."""
        if body.get("tools"):
            if not any(m["role"] == "tool" for m in body["messages"]):
                return 200, call("project_read")
            return 200, {"role": "assistant", "content": "Pronto."}
        return 200, {"role": "assistant", "content": json.dumps(good_result(self.criteria(body)))}


def call(name, **args):
    return {"role": "assistant", "content": None, "tool_calls": [{"id": f"c-{name}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}


def tool_results(body):
    return [m["content"] for m in body["messages"] if m["role"] == "tool"]


