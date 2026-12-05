from django.conf import settings

from rest_framework.throttling import (
    SimpleRateThrottle,
    UserRateThrottle,
    AnonRateThrottle,
)


# General authenticated API requests
class GeneralUserThrottle(UserRateThrottle):

    scope = "user"

    def allow_request(self, request, view):

        if not settings.PRODUCTION_MODE:
            return True

        return super().allow_request(request, view)


# General anonymous API requests
class GeneralAnonThrottle(AnonRateThrottle):

    scope = "anon"

    def allow_request(self, request, view):

        if not settings.PRODUCTION_MODE:
            return True

        return super().allow_request(request, view)


# Base throttle for IP-based restrictions
class IPBasedThrottle(SimpleRateThrottle):

    def allow_request(self, request, view):

        if not settings.PRODUCTION_MODE:
            return True

        return super().allow_request(request, view)

    def get_cache_key(self, request, view):

        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


# Registration rate limit
class RegisterThrottle(IPBasedThrottle):

    scope = "register"


# Login rate limit
class LoginThrottle(IPBasedThrottle):

    scope = "login"


# AI query rate limit
class AIQueryThrottle(GeneralUserThrottle):

    scope = "ai_query"


# Document upload rate limit
class DocumentUploadThrottle(GeneralUserThrottle):

    scope = "document_upload"

    def allow_request(self, request, view):

        # Do not count document listing requests
        # against the document upload limit.
        if request.method != "POST":
            return True

        return super().allow_request(request, view)


# Document retrieval rate limit
class RetrievalThrottle(GeneralUserThrottle):

    scope = "retrieval"