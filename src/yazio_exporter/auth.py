"""
Authentication: login and token management.
"""

import os

import requests

from yazio_exporter.client import YazioClient
from yazio_exporter.constants import API_VERSION, BASE_URL, REQUEST_TIMEOUT
from yazio_exporter.exceptions import AuthenticationError
from yazio_exporter.private_files import open_private_output

# Hardcoded Yazio client credentials (from API spec)
CLIENT_ID = "1_4hiybetvfksgw40o0sog4s884kwc840wwso8go4k8c04goo4c"
CLIENT_SECRET = "6rok2m65xuskgkgogw40wkkk8sw0osg84s8cggsc4woos4s8o"


def login(email: str, password: str, client: YazioClient | None = None) -> str:
    """
    Authenticate with Yazio API and return access token.

    Args:
        email: User email
        password: User password
        client: Optional YazioClient configured for the Yazio HTTPS API

    Returns:
        Access token string

    Raises:
        AuthenticationError: If authentication fails
    """
    if client is not None and client.base_url != BASE_URL:
        raise AuthenticationError("Sign-in is restricted to the Yazio HTTPS API.")
    api_version = client.api_version if client is not None else API_VERSION
    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "username": email,
        "password": password,
        "grant_type": "password",
    }

    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.post(
                f"{BASE_URL}/{api_version}/oauth/token", json=payload, allow_redirects=False, timeout=REQUEST_TIMEOUT
            )
    except requests.RequestException:
        raise AuthenticationError("Could not connect securely to the Yazio sign-in service.") from None

    if 300 <= response.status_code < 400:
        raise AuthenticationError("Yazio sign-in returned an unexpected redirect.")
    if not 200 <= response.status_code < 300:
        raise AuthenticationError(f"Yazio sign-in failed (HTTP {response.status_code}).")

    try:
        token = response.json()["access_token"]
    except (ValueError, KeyError, TypeError):
        raise AuthenticationError("Yazio returned an invalid sign-in response.") from None
    if not isinstance(token, str) or not token or any(character.isspace() for character in token):
        raise AuthenticationError("Yazio returned an invalid access token.")
    return token


def login_and_save(email: str, password: str, token_file: str) -> str:
    """
    Login and save token to file with restrictive permissions.

    Args:
        email: User email
        password: User password
        token_file: Path to save token

    Returns:
        Access token string

    Note:
        File is created with 0600 permissions (owner read/write only)
    """
    token = login(email, password)

    with open_private_output(token_file) as f:
        f.write(token)

    return token


def load_token(token_file: str) -> str:
    """
    Load access token from a file.

    Args:
        token_file: Path to token file

    Returns:
        Access token string

    Raises:
        FileNotFoundError: If token file does not exist
        ValueError: If the token file is empty or accessible to other users
    """
    with open(token_file, encoding="utf-8") as f:
        if os.name == "posix" and os.fstat(f.fileno()).st_mode & 0o077:
            raise ValueError("Token file is accessible to other users. Run login again in your private home directory.")
        token = f.read().strip()

    if not token:
        raise ValueError(f"Token file is empty: {token_file}")

    return token


def make_authenticated_client(token_file: str) -> YazioClient:
    """
    Create an authenticated YazioClient from a token file.

    Args:
        token_file: Path to token file

    Returns:
        Authenticated YazioClient instance
    """
    token = load_token(token_file)
    client = YazioClient()
    client.set_token(token)
    return client
