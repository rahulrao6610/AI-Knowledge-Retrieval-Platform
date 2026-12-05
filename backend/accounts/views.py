from config.throttles import (
    RegisterThrottle,
    LoginThrottle,
    GeneralAnonThrottle,
    GeneralUserThrottle,
)
from django.shortcuts import render
from collections.abc import Mapping
# Create your views here.
from django.contrib.auth import authenticate
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token

from accounts.serializers import RegisterSerializer


class RegisterView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [
        GeneralAnonThrottle,
        GeneralUserThrottle,
        RegisterThrottle,
    ]
    def post(self, request):

        serializer = RegisterSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.save()

            token, created = Token.objects.get_or_create(
                user=user
            )

            return Response({
                "message": "Account created successfully.",
                "token": token.key,
                "username": user.username,
                "email": user.email
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



class LoginView(APIView):

    permission_classes = [AllowAny]
    throttle_classes = [
        GeneralAnonThrottle,
        GeneralUserThrottle,
        RegisterThrottle,
    ]
    def post(self, request):

        # Validate request structure
        if not isinstance(request.data, Mapping):

            return Response(
                {
                    "error": "Request body must be an object."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        username = request.data.get("username", "")
        password = request.data.get("password", "")

        # Validate credential types
        if (
            not isinstance(username, str)
            or not isinstance(password, str)
        ):

            return Response(
                {
                    "error": (
                        "Username and password "
                        "must be strings."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        username = username.strip()

        # Validate missing credentials
        if not username or not password:

            return Response(
                {
                    "error": (
                        "Username and password are required."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Prevent excessively large credentials
        if len(username) > 150 or len(password) > 1024:

            return Response(
                {
                    "error": "Invalid credential length."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is None:

            return Response(
                {
                    "error": "Invalid username or password."
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        token, created = Token.objects.get_or_create(
            user=user
        )

        return Response(
            {
                "message": "Login successful.",
                "token": token.key,
                "username": user.username,
                "email": user.email
            },
            status=status.HTTP_200_OK
        )



class LogoutView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        if request.auth:
            request.auth.delete()

        return Response({
            "message": "Logged out successfully."
        })