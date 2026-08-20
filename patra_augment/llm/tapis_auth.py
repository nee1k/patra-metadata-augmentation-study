"""Tapis v3 OAuth2 password-grant token minting.

    POST https://tacc.tapis.io/v3/oauth2/tokens
    {"username": ..., "password": ..., "grant_type": "password"}
    -> result.access_token.access_token   (expires_in: 14400 = 4h)

Confirmed against tapis.readthedocs.io's authentication docs and the
TACC Tapis CLI tutorial, and against the user's own working curl, which
sends the minted token as `X-Tapis-Token` -- *not* `Authorization: Bearer`.

Credential handling: the password is never logged, never written to disk,
and never placed anywhere the repo tracks. It is read from
TAPIS_USERNAME/TAPIS_PASSWORD (config.py, itself just os.environ) or, if
absent, prompted for interactively via getpass so it never lands in shell
history either.
"""

from __future__ import annotations

import getpass
import time
from dataclasses import dataclass

import requests

from ..config import TapisConfig

# Small clock-skew / in-flight-request buffer so a token isn't judged valid
# for a request that will still be in flight after it actually expires.
_EXPIRY_BUFFER_SECONDS = 60


class TapisAuthError(RuntimeError):
    pass


@dataclass
class _Token:
    access_token: str
    expires_at: float  # time.time()-based

    def is_valid(self) -> bool:
        return time.time() < (self.expires_at - _EXPIRY_BUFFER_SECONDS)


class TapisTokenManager:
    def __init__(self, config: TapisConfig | None = None, *, interactive: bool = True):
        self.config = config or TapisConfig()
        self.interactive = interactive
        self._token: _Token | None = None
        self._session = requests.Session()

    def _credentials(self) -> tuple[str, str]:
        username = self.config.username
        password = self.config.password
        if username and password:
            return username, password
        if not self.interactive:
            raise TapisAuthError(
                "TAPIS_USERNAME/TAPIS_PASSWORD are not set and interactive "
                "prompting is disabled. Set both env vars, or run "
                "`patra-augment token` interactively."
            )
        if not username:
            username = input("Tapis username: ").strip()
        if not password:
            password = getpass.getpass("Tapis password: ")
        return username, password

    def mint(self) -> str:
        username, password = self._credentials()
        resp = self._session.post(
            self.config.token_url,
            json={"username": username, "password": password, "grant_type": "password"},
            timeout=30,
        )
        if resp.status_code != 200:
            # Never echo the response body -- it can, in principle, echo
            # request fields back.
            raise TapisAuthError(
                f"Tapis token mint failed: HTTP {resp.status_code} from {self.config.token_url}"
            )
        try:
            body = resp.json()
            access_token = body["result"]["access_token"]["access_token"]
            expires_in = body["result"]["access_token"]["expires_in"]
        except (KeyError, TypeError, ValueError) as exc:
            raise TapisAuthError(
                "Tapis token response did not match the expected "
                "result.access_token.{access_token,expires_in} shape"
            ) from exc

        self._token = _Token(access_token=access_token, expires_at=time.time() + float(expires_in))
        return self._token.access_token

    @property
    def token(self) -> str:
        if self._token is None or not self._token.is_valid():
            return self.mint()
        return self._token.access_token

    def invalidate(self) -> None:
        """Force the next `.token` access to re-mint (used after a 401)."""
        self._token = None
