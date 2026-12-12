import os
import time
import socket
import pytest
from subprocess import Popen, PIPE, TimeoutExpired
from pathlib import Path
from secrets import token_hex
from shutil import which

from ru.hse.client.Client import Client


def _wait_server(process: Popen, log: Path) -> None:
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(log.read_text())
        if "Server is running on" in log.read_text():
            return
        time.sleep(0.1)
    raise RuntimeError(f"Server startup timed out. {log.read_text()}")


class TestServerClientSystem:
    @pytest.fixture(scope="module")
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield server_url
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"

        java = which("java")
        if java is None:
            raise RuntimeError("Java is required for server tests")
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        workdir = tmp_path_factory.mktemp("server")
        log = workdir / "server.log"
        with log.open("w") as output, Popen(
            [str(Path(java).resolve()), "-jar", str(jar_path), str(port)],
            cwd=workdir,
            stdout=output,
            stdin=PIPE,
            text=True,
        ) as process:
            try:
                _wait_server(process, log)
                yield f"http://127.0.0.1:{port}"
            finally:
                try:
                    process.communicate("stop\n", timeout=5)
                except TimeoutExpired:
                    process.kill()
                    process.wait()

    @pytest.fixture
    def client(self, server_for_tests):
        return Client(server_for_tests, None)

    def test_client_register_success(self, client):
        rand_value = token_hex(6)
        login = f"loginRegisterCorrect_{rand_value}"

        account = client.register(login, "somePassword")

        assert account is not None
        assert type(account.active_session) is int and account.active_session >= 0

        assert client.logout(account)

    def test_client_login_success(self, client):
        rand_value = token_hex(6)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = client.register(login, "somePassword")
        assert client.logout(account)

        account = client.login(login, "somePassword")

        assert account is not None
        assert type(account.active_session) is int and account.active_session >= 0

        assert client.logout(account)
