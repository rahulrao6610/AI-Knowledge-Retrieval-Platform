from types import SimpleNamespace

from django.test import override_settings
from django.contrib.auth.models import AnonymousUser

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.test import (
    APIRequestFactory,
    force_authenticate,
)

from config.throttles import (
    GeneralUserThrottle,
    GeneralAnonThrottle,
    RegisterThrottle,
    LoginThrottle,
    AIQueryThrottle,
    DocumentUploadThrottle,
    RetrievalThrottle,
)


factory = APIRequestFactory()

test_user = SimpleNamespace(
    pk="throttle_test_user",
    is_authenticated=True,
    is_active=True,
)

results = []


def create_test_view(throttle_class):

    class ThrottleTestView(APIView):

        authentication_classes = []

        permission_classes = [AllowAny]

        throttle_classes = [throttle_class]

        def post(self, request):
            return Response({"success": True})

        def get(self, request):
            return Response({"success": True})

    return ThrottleTestView.as_view()


def send_request(view, authenticated=True, method="POST"):

    if method == "GET":
        request = factory.get(
            "/throttle-test/",
            REMOTE_ADDR="192.0.2.10",
        )
    else:
        request = factory.post(
            "/throttle-test/",
            {},
            format="json",
            REMOTE_ADDR="192.0.2.10",
        )

    user = test_user if authenticated else AnonymousUser()

    force_authenticate(request, user=user)

    return view(request).status_code


def record_result(name, passed):

    results.append(passed)

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {name}")


def test_rate_limit(
    name,
    throttle_class,
    limit,
    authenticated=True,
):

    view = create_test_view(throttle_class)

    status_codes = [
        send_request(view, authenticated)
        for _ in range(limit + 1)
    ]

    allowed = all(
        code == 200
        for code in status_codes[:limit]
    )

    blocked = status_codes[-1] == 429

    record_result(
        name,
        allowed and blocked,
    )

    print(f"  Allowed requests: {status_codes.count(200)}")
    print(f"  Final status code: {status_codes[-1]}")
    print()


def run_tests():

    print("=" * 55)
    print("API THROTTLING EVALUATION")
    print("=" * 55)

    # Isolated cache for testing.
    # Existing application cache is not cleared.

    with override_settings(
        PRODUCTION_MODE=True,
        CACHES={
            "default": {
                "BACKEND": (
                    "django.core.cache.backends.locmem."
                    "LocMemCache"
                ),
                "LOCATION": "isolated-throttling-evaluation",
            }
        },
    ):

        test_rate_limit(
            "Login throttle",
            LoginThrottle,
            5,
            authenticated=False,
        )

        test_rate_limit(
            "Registration throttle",
            RegisterThrottle,
            5,
            authenticated=False,
        )

        test_rate_limit(
            "AI query throttle",
            AIQueryThrottle,
            10,
        )

        test_rate_limit(
            "Document upload throttle",
            DocumentUploadThrottle,
            5,
        )

        test_rate_limit(
            "Retrieval throttle",
            RetrievalThrottle,
            20,
        )

        test_rate_limit(
            "General user throttle",
            GeneralUserThrottle,
            120,
        )

        test_rate_limit(
            "Anonymous throttle",
            GeneralAnonThrottle,
            30,
            authenticated=False,
        )

        # GET requests must not consume
        # the document upload allowance.

        upload_view = create_test_view(
            DocumentUploadThrottle
        )

        get_codes = [
            send_request(
                upload_view,
                method="GET",
            )
            for _ in range(10)
        ]

        record_result(
            "Document listing bypasses upload throttle",
            all(code == 200 for code in get_codes),
        )

        record_result(
            "Upload limit remains enforced",
            send_request(upload_view) == 429,
        )

        # Verify throttling is disabled
        # during local development.

        with override_settings(
            PRODUCTION_MODE=False
        ):

            login_view = create_test_view(
                LoginThrottle
            )

            codes = [
                send_request(
                    login_view,
                    authenticated=False,
                )
                for _ in range(10)
            ]

            record_result(
                "Development mode bypass",
                all(code == 200 for code in codes),
            )

    passed = sum(results)
    total = len(results)

    print()
    print("=" * 55)
    print("FINAL TEST SUMMARY")
    print("=" * 55)

    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Pass rate: {passed / total * 100:.2f}%")

    print("=" * 55)


run_tests()