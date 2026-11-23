from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from helve_api import HelveError, validate_api_key


class HelveProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        # Zero-credit key check via GET /v1/jobs/<sentinel-uuid>.
        try:
            validate_api_key(credentials.get("api_key"))
        except HelveError as error:
            raise ToolProviderCredentialValidationError(str(error)) from None
