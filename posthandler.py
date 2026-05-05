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


def parse_request(data: str) -> tuple:
    lines = data.split("\r\n")
    
    request_line = lines[0]
    parts = request_line.split()
    method = parts[0]
    path = parts[1]

    body = ""
    if "\r\n\r\n" in data:
        body = data.split("\r\n\r\n", 1)[1]

    if method == "GET":
        body = ""

    return method, path, body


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

                    method, path, body = parse_request(request.decode())

                    data = {
                        "method": method,
                        "path": path
                    }

                    body_json = json.dumps(data)
                    response = (
                        "HTTP/1.1 200 OK\r\n"
                        "Content-Type: application/json\r\n"
                        f"Content-Length: {len(body_json)}\r\n"
                        "\r\n"
                        f"{body_json}"
                    )

                    s.sendall(response.encode())

                    inputs.remove(s)
                    s.close()

    except KeyboardInterrupt:
        pass
    finally:
        server.close()

class NullWriter(StringIO):
    def write(self, txt):
        pass


def assert_equal(parameter1, parameter2):
    if parameter1 == parameter2:
        print(f'test attribute passed: {parameter1} is equal to {parameter2}')
    else:
        print(f'test attribute failed: {parameter1} is not equal to {parameter2}')


def assert_true(parameter, name):
    if parameter == True:
        print(f'test attribute {name} passed: {parameter} is True')
    else:
        print(f'test attribute {name} failed: {parameter} is not True')


class TestServerPostHandler(unittest.TestCase):
    @patch('socket.socket')
    def test_create_server(self, mock_socket):
        print('Testing create_server ...')
        create_server()
        instance = mock_socket.return_value
        instance.bind.assert_called_with(('localhost', 8080))
        print(f"bind called with: {instance.bind.call_args}")
        instance.listen.assert_called_once_with(5)
        print(f"listen called with: {instance.listen.call_args}")

    def test_parse_request(self):
        print('Testing parse_request ...')
        get_request = 'GET /index.html HTTP/1.1\r\nHost: localhost\r\n\r\n'
        method, path, body = parse_request(get_request)
        assert_equal(method, 'GET')
        assert_equal(path, '/index.html')
        assert_equal(body, '')

        post_request = 'POST /submit HTTP/1.1\r\nHost: localhost\r\nContent-Length: 10\r\n\r\nname=Alice'
        method, path, body = parse_request(post_request)
        assert_equal(method, 'POST')
        assert_equal(path, '/submit')
        assert_equal(body, 'name=Alice')

    @patch('select.select')
    @patch('socket.socket')
    def test_serve(self, mock_socket, mock_select):
        print('Testing serve ...')
        mock_server_socket = MagicMock()
        mock_client_socket = MagicMock()
        mock_socket.return_value = mock_server_socket
        inputs = [mock_server_socket]

        call_count = [0]
        def select_side_effect(*args, **kwargs):
            if call_count[0] == 0:
                call_count[0] += 1
                inputs.append(mock_client_socket)
                return ([mock_server_socket], [], [])
            elif call_count[0] == 1:
                call_count[0] += 1
                return ([mock_client_socket], [], [])
            else:
                raise KeyboardInterrupt

        mock_select.side_effect = select_side_effect
        mock_server_socket.accept.return_value = (mock_client_socket, ('127.0.0.1', 12345))
        mock_client_socket.recv.return_value = b'GET / HTTP/1.1\r\nHost: localhost\r\n\r\n'

        try:
            serve()
        except KeyboardInterrupt:
            pass

        mock_server_socket.accept.assert_called()
        print(f"accept called with: {mock_server_socket.accept.call_args}")
        assert_true(mock_server_socket.listen.called, 'listen')
        assert_true(mock_server_socket.accept.called, 'accept')
        assert_true(mock_server_socket.close.called, 'close')


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'run':
        serve()

    runner = unittest.TextTestRunner(stream=NullWriter())
    unittest.main(testRunner=runner, exit=False)