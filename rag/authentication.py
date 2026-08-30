from rest_framework.authentication import BaseAuthentication
from rest_framework import exceptions

from .models import Business


class BusinessAPIKeyAuthentication(BaseAuthentication):
    """Authenticate requests using an X-API-Key header or api_key param returning the Business as the user."""

    def authenticate(self, request):
        api_key = (
            request.headers.get("X-API-Key")
            or request.data.get("api_key")
            or request.query_params.get("api_key")
        )
        if not api_key:
            return None

        api_key = str(api_key).strip()
        business = Business.objects.filter(api_key=api_key).first()
        if not business:
            raise exceptions.AuthenticationFailed("Invalid API key.")

        # DRF will set request.user to this object. We also attach the business for convenience.
        return (business, None)
