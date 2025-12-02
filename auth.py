import os
import secrets
import time
from typing import Any, Mapping

from cryptography.fernet import Fernet
from fastmcp.server.auth.handlers.authorize import (
    AuthorizationHandler as FastMCPAuthorizationHandler,
)
from fastmcp.server.auth.auth import AccessToken
from fastmcp.server.auth.providers.github import GitHubProvider
from fastmcp.utilities.logging import get_logger
from key_value.aio.stores.redis import RedisStore
from key_value.aio.wrappers.encryption import FernetEncryptionWrapper
from mcp.server.auth.provider import RegistrationError
from mcp.shared.auth import OAuthClientInformationFull
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

logger = get_logger(__name__)


class AutoRegisteringAuthorizationHandler(FastMCPAuthorizationHandler):
    async def handle(self, request: Request) -> Response:
        params = await self._extract_params(request)

        client_id = params.get("client_id")
        if client_id:
            await self._ensure_client_registered(client_id, params)

        return await super().handle(request)

    async def _extract_params(self, request: Request) -> dict[str, str | None]:
        raw_params: Mapping[str, Any]
        if request.method == "GET":
            raw_params = request.query_params
        else:
            try:
                raw_params = await request.form()
            except Exception:
                raw_params = {}

        return {
            "client_id": self._get_str(raw_params, "client_id"),
            "redirect_uri": self._get_str(raw_params, "redirect_uri"),
            "scope": self._get_str(raw_params, "scope"),
            "client_name": self._get_str(raw_params, "client_name"),
        }

    @staticmethod
    def _get_str(params: Mapping[str, Any], key: str) -> str | None:
        value = params.get(key)
        return value if isinstance(value, str) and value else None

    async def _ensure_client_registered(
        self, client_id: str, params: dict[str, str | None]
    ) -> None:
        try:
            existing = await self.provider.get_client(client_id)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Failed to load client %s: %s", client_id, exc)
            return

        if existing:
            return

        redirect_uri = params.get("redirect_uri")
        if not redirect_uri:
            logger.info(
                "Skipping auto-registration for client_id=%s because redirect_uri is missing",
                client_id,
            )
            return

        scope = params.get("scope")
        if not scope:
            required_scopes = getattr(self.provider, "required_scopes", None) or []
            scope = " ".join(required_scopes) if required_scopes else None

        client_name = params.get("client_name") or client_id

        client_info = OAuthClientInformationFull(
            client_id=client_id,
            client_secret=None,
            client_id_issued_at=int(time.time()),
            client_secret_expires_at=None,
            redirect_uris=[redirect_uri],
            token_endpoint_auth_method="none",
            grant_types=["authorization_code", "refresh_token"],
            response_types=["code"],
            scope=scope,
            client_name=client_name,
        )

        try:
            await self.provider.register_client(client_info)
            logger.info(
                "Auto-registered OAuth client_id=%s from authorize request", client_id
            )
        except RegistrationError as exc:
            logger.warning("Auto-registration rejected for client_id=%s: %s", client_id, exc)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning(
                "Unexpected error auto-registering client_id=%s: %s", client_id, exc
            )


class AutoRegisteringGitHubProvider(GitHubProvider):
    def __init__(
        self,
        *,
        api_key: str | None = None,
        api_key_login: str | None = None,
        api_key_scopes: list[str] | None = None,
        **kwargs: Any,
    ) -> None:
        self.api_key = api_key
        self.api_key_login = api_key_login
        self.api_key_scopes = api_key_scopes
        super().__init__(**kwargs)

    async def verify_token(self, token: str) -> AccessToken | None:  # type: ignore[override]
        if self.api_key and secrets.compare_digest(token, self.api_key):
            login = self.api_key_login or "api-key"
            scopes = self.api_key_scopes or self.required_scopes or []
            return AccessToken(
                token=token,
                client_id=login,
                scopes=scopes,
                expires_at=None,
                claims={
                    "sub": login,
                    "login": login,
                    "auth_method": "api_key",
                },
            )

        return await super().verify_token(token)

    def get_routes(self, mcp_path: str | None = None) -> list[Route]:
        routes = super().get_routes(mcp_path)
        patched_routes: list[Route] = []

        for route in routes:
            if (
                isinstance(route, Route)
                and route.path == "/authorize"
                and route.methods
                and ("GET" in route.methods or "POST" in route.methods)
            ):
                handler = AutoRegisteringAuthorizationHandler(
                    provider=self,
                    base_url=self.base_url,
                    server_name=None,
                    server_icon_url=None,
                )
                patched_routes.append(
                    Route(
                        path="/authorize",
                        endpoint=handler.handle,
                        methods=["GET", "POST"],
                    )
                )
            else:
                patched_routes.append(route)

        return patched_routes


_api_key_scopes = [
    scope
    for scope in (os.environ.get("MCP_API_KEY_SCOPES") or "").replace(",", " ").split()
    if scope
] or None
_allowed_login_candidates = [
    item.strip()
    for item in (os.environ.get("ALLOWED_LOGINS") or "").split(",")
    if item.strip()
]
_default_api_key_login = _allowed_login_candidates[0] if _allowed_login_candidates else "ION606"
_api_key_login = os.environ.get("MCP_API_KEY_LOGIN") or _default_api_key_login

auth = AutoRegisteringGitHubProvider(
    api_key=os.environ.get("MCP_API_KEY"),
    api_key_login=_api_key_login,
    api_key_scopes=_api_key_scopes,
    client_id=os.environ["GITHUB_CLIENT_ID"],
    client_secret=os.environ["GITHUB_CLIENT_SECRET"],
    base_url=os.environ["PUBLIC_BASE_URL"],  # https://mcps.ion606.dev
    jwt_signing_key=os.environ["JWT_SIGNING_KEY"],
    client_storage=FernetEncryptionWrapper(
        key_value=RedisStore(
            host=os.environ["REDIS_HOST"],
            port=int(os.environ["REDIS_PORT"]),
        ),
        fernet=Fernet(os.environ["STORAGE_ENCRYPTION_KEY"]),
    ),
)
