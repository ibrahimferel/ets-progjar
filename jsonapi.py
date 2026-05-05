import socket
import select
import json
import unittest
from unittest.mock import patch, MagicMock
from io import StringIO
import sys


def create_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('localhost', 8080))
    server.listen(5)
    return server


def make_json_response(data: dict) -> bytes:
    body = json.dumps(data)
    response = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: application/json\r\n"
        f"Content-Length: {len(body)}\r\n"
        "\r\n"
        f"{body}"
    )
    return response.encode()


def serve():
    server = create_server()
    inputs = [server]

    try:
        while True:
            readable, _, _ = select.select(inputs, [], [])

            for s in readable:
                if s is server:
                    client, addr = server.accept()
                    inputs.append(client)
                else:
                    request = s.recv(1024)

                    if not request:
                        inputs.remove(s)
                        s.close()
                        continue

                    try:
                        line = request.decode().splitlines()[0]
                        method, path, _ = line.split()
                    except:
                        method, path = "GET", "/"

                    if method == "GET" and path == "/":
                        data = {"message": "Hello, World!", "status": "ok"}
                    else:
                        data = {"error": "Not Found"}

                    response = make_json_response(data)
                    s.sendall(response)

                    inputs.remove(s)
                    s.close()

    except KeyboardInterrupt:
        pass
    finally:
        server.close()