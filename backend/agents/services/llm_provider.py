
import logging
import re
import requests

from django.conf import settings


logger = logging.getLogger(__name__)


class LLMProvider:

    # ==================================================
    # 1. Identify configured provider
    # ==================================================

    def get_provider(self):

        return settings.LLM_PROVIDER


    # ==================================================
    # 2. Common LLM interface
    # ==================================================

    def generate(
        self,
        messages,
        num_predict=700,
        num_ctx=4096,
        json_mode=False
    ):

        provider = self.get_provider()

        logger.info(
            "Generating response using LLM provider=%s",
            provider
        )

        if provider == "ollama":

            return self.call_ollama(
                messages=messages,
                num_predict=num_predict,
                num_ctx=num_ctx,
                json_mode=json_mode
            )

        if provider == "gemini":

            return self.call_gemini(
                messages=messages,
                num_predict=num_predict,
                json_mode=json_mode
            )

        raise RuntimeError(
            "Unsupported LLM provider."
        )


    # ==================================================
    # 3. Local Ollama integration
    # ==================================================

    def call_ollama(
        self,
        messages,
        num_predict=700,
        num_ctx=4096,
        json_mode=False
    ):

        payload = {
            "model": settings.OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.0,
                "num_ctx": num_ctx,
                "num_predict": num_predict,
                "seed": 42
            }
        }

        if json_mode:
            payload["format"] = "json"

        try:

            response = requests.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json=payload,
                timeout=(5, 300)
            )

            response.raise_for_status()

            result = response.json()

            answer = result["message"]["content"].strip()

            if not answer:

                raise RuntimeError(
                    "Ollama returned an empty response."
                )

            return answer

        except requests.exceptions.ConnectionError:

            raise RuntimeError(
                "Cannot connect to Ollama. "
                "Make sure Ollama is running."
            ) from None

        except requests.exceptions.Timeout:

            raise RuntimeError(
                "Ollama response timed out."
            ) from None

        except requests.exceptions.RequestException:

            raise RuntimeError(
                "Ollama request failed."
            ) from None

        except (KeyError, ValueError, TypeError, AttributeError):

            raise RuntimeError(
                "Invalid response received from Ollama."
            ) from None


    # ==================================================
    # 4. Convert messages to Gemini format
    # ==================================================

    def prepare_gemini_messages(self, messages):

        system_messages = []

        contents = []

        for message in messages:

            role = message.get("role")

            content = message.get("content")

            if not isinstance(content, str):

                raise ValueError(
                    "Message content must be text."
                )

            if not content.strip():
                continue

            if role == "system":

                system_messages.append(content)

            elif role in ("user", "assistant"):

                gemini_role = (
                    "model"
                    if role == "assistant"
                    else "user"
                )

                contents.append({
                    "role": gemini_role,
                    "parts": [
                        {"text": content}
                    ]
                })

            else:

                raise ValueError(
                    "Unsupported message role."
                )

        if not contents:

            raise ValueError(
                "At least one content message is required."
            )

        return system_messages, contents


    # ==================================================
    # 5. Cloud Gemini integration
    # ==================================================

    def call_gemini(
        self,
        messages,
        num_predict=700,
        json_mode=False
    ):

        api_key = settings.GEMINI_API_KEY

        model = settings.GEMINI_MODEL

        if not api_key:

            raise RuntimeError(
                "Gemini API key is not configured."
            )

        if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):

            raise RuntimeError(
                "Invalid Gemini model name."
            )

        system_messages, contents = (
            self.prepare_gemini_messages(messages)
        )

        generation_config = {
            "temperature": 0.0,
            "maxOutputTokens": num_predict
        }

        if json_mode:

            generation_config[
                "responseMimeType"
            ] = "application/json"

        payload = {
            "contents": contents,
            "generationConfig": generation_config
        }

        if system_messages:

            payload["systemInstruction"] = {
                "parts": [
                    {
                        "text": "\n\n".join(
                            system_messages
                        )
                    }
                ]
            }

        headers = {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json"
        }

        url = (
            f"{settings.GEMINI_BASE_URL}/models/"
            f"{model}:generateContent"
        )

        try:

            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=(5, 120),
                allow_redirects=False
            )

            if response.status_code != 200:

                logger.warning(
                    "Gemini API returned HTTP %s",
                    response.status_code
                )

                if response.status_code == 429:

                    raise RuntimeError(
                        "Gemini API quota or rate "
                        "limit exceeded."
                    )

                raise RuntimeError(
                    "Gemini API request failed "
                    f"with HTTP {response.status_code}."
                )

            result = response.json()

            candidates = result.get(
                "candidates", []
            )

            if not candidates:

                raise RuntimeError(
                    "Gemini returned no response candidates."
                )

            candidate = candidates[0]

            finish_reason = candidate.get(
                "finishReason"
            )

            if finish_reason != "STOP":

                raise RuntimeError(
                    "Gemini response did not complete normally."
                )

            parts = candidate.get(
                "content", {}
            ).get("parts", [])

            answer = "".join(
                part["text"]
                for part in parts
                if isinstance(part.get("text"), str)
                and not part.get("thought", False)
            ).strip()

            if not answer:

                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            usage = result.get(
                "usageMetadata", {}
            )

            logger.info(
                "Gemini token usage: input=%s "
                "output=%s total=%s",
                usage.get("promptTokenCount"),
                usage.get("candidatesTokenCount"),
                usage.get("totalTokenCount")
            )

            return answer

        except requests.exceptions.Timeout:

            raise RuntimeError(
                "Gemini API request timed out."
            ) from None

        except requests.exceptions.ConnectionError:

            raise RuntimeError(
                "Cannot connect to Gemini API."
            ) from None

        except requests.exceptions.RequestException:

            raise RuntimeError(
                "Gemini API communication failed."
            ) from None

        except (KeyError, ValueError, TypeError, AttributeError):

            raise RuntimeError(
                "Invalid response received from Gemini."
            ) from None


# Shared provider instance

llm_provider = LLMProvider()
