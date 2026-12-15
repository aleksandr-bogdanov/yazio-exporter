import json
import os
import stat
import sys

import pytest
import requests

from yazio_exporter import cli
from yazio_exporter.auth import load_token, login
from yazio_exporter.client import YazioClient
from yazio_exporter.exceptions import APIError, AuthenticationError
from yazio_exporter.private_files import open_private_output


def test_login_rejects_redirect_and_ignores_environment(monkeypatch):
    def post(session, url, *, json, allow_redirects, timeout):
        assert url == "https://yzapi.yazio.com/v15/oauth/token"
        assert json["password"] == "fake-password"
        assert session.trust_env is False
        assert allow_redirects is False
        assert timeout == 30
        response = requests.Response()
        response.status_code = 307
        return response

    monkeypatch.setattr(requests.Session, "post", post)

    with pytest.raises(AuthenticationError, match="unexpected redirect"):
        login("user@example.com", "fake-password")


def test_authenticated_request_rejects_redirect(monkeypatch):
    client = YazioClient()
    client.set_token("fake-token")

    def get(url, *, timeout, allow_redirects):
        assert client.session.trust_env is False
        assert allow_redirects is False
        response = requests.Response()
        response.status_code = 308
        return response

    monkeypatch.setattr(client.session, "get", get)

    with pytest.raises(APIError, match="unexpected redirect"):
        client.get("user")


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX file permissions")
def test_export_all_from_cli_writes_private_files_without_saving_token(monkeypatch, tmp_path, capsys):
    def send(session, request, **kwargs):
        assert not session.trust_env
        assert kwargs["verify"] is True
        if request.method == "POST":
            assert request.url == "https://yzapi.yazio.com/v15/oauth/token"
            assert json.loads(request.body)["password"] == "fake-password"
            data = {"access_token": "fake-token"}
        else:
            assert request.url == "https://yzapi.yazio.com/v15/user"
            assert request.headers["Authorization"] == "Bearer fake-token"
            data = {"id": 123}
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps(data).encode()
        return response

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(requests.Session, "send", send)
    monkeypatch.setattr(cli, "getpass", lambda prompt: "fake-password")
    monkeypatch.setattr("yazio_exporter.export_all.auto_discover_months", lambda *args: [])
    monkeypatch.setattr("yazio_exporter.export_all.fetch_weight_range", lambda *args: [])
    monkeypatch.setattr("yazio_exporter.export_all.fetch_all_nutrients", lambda *args: {})
    monkeypatch.setattr(sys, "argv", ["yazio-exporter", "export-all", "user@example.com"])

    assert cli.main() == 0
    output = tmp_path / "output"
    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert json.loads((output / "profile.json").read_text()) == {"id": 123}
    assert (output / "llm_prompt.txt").exists()
    assert all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in output.iterdir())
    assert list(tmp_path.iterdir()) == [output]
    logs = capsys.readouterr()
    assert "fake-token" not in logs.out + logs.err
    assert "fake-password" not in logs.out + logs.err


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX file permissions")
def test_private_output_replaces_existing_file_with_owner_only_permissions(tmp_path):
    destination = tmp_path / "export.json"
    destination.write_text("previous")
    destination.chmod(0o644)

    with open_private_output(destination) as output:
        assert stat.S_IMODE(os.fstat(output.fileno()).st_mode) == 0o600
        output.write("private")
        assert destination.read_text() == "previous"

    assert destination.read_text() == "private"
    assert stat.S_IMODE(destination.stat().st_mode) == 0o600


def test_private_output_keeps_old_file_if_write_fails(tmp_path):
    destination = tmp_path / "export.json"
    destination.write_text("previous")

    with pytest.raises(RuntimeError), open_private_output(destination) as output:
        output.write("partial")
        raise RuntimeError

    assert destination.read_text() == "previous"
    assert list(tmp_path.iterdir()) == [destination]


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX file permissions")
def test_broadly_readable_token_is_rejected(tmp_path):
    token = tmp_path / "token.txt"
    token.write_text("fake-token")
    token.chmod(0o644)

    with pytest.raises(ValueError, match="Token file is accessible"):
        load_token(str(token))
