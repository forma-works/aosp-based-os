"""Tool-free author for a llama.cpp server on the same development machine."""
import http.client
import json

from bridge import INSTRUCTIONS


def infer(prompt, base):
    packet = json.dumps(dict(request=prompt, layout=base), ensure_ascii=False)
    request = {
        "messages": [{"role": "system", "content": INSTRUCTIONS},
                     {"role": "user", "content": packet}],
        "temperature": 0, "max_tokens": 384,
        "chat_template_kwargs": {"enable_thinking": False},
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "edits", "strict": True,
            "schema": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}
        }}
    }
    # Fixed loopback endpoint. No proxy settings, external redirects or fallback.
    client = http.client.HTTPConnection("127.0.0.1", 18085, timeout=120)
    try:
        client.request("POST", "/v1/chat/completions", json.dumps(request),
                       headers={"Content-Type": "application/json"})
        response = client.getresponse()
        raw = response.read(65537)
        if response.status != 200 or len(raw) > 65536:
            raise ValueError(f"Local inference failed ({response.status})")
        try:
            choice = json.loads(raw)["choices"][0]
            text = choice["message"]["content"]
            if choice["finish_reason"] != "stop" or not isinstance(text, str) or len(text) > 16384:
                raise ValueError("Incomplete response")
            return json.loads(text)
        except (IndexError, KeyError, TypeError) as error:
            raise ValueError("Invalid inference response") from error
    except http.client.HTTPException as error:
        raise ValueError("Local author unavailable") from error
    finally:
        client.close()
