import logging
import re
import time
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

class LLMServiceError(RuntimeError):
    """A provider request failed; safe to handle with verified fallback."""

class LLMProvider:
    def get_provider(self):
        return settings.LLM_PROVIDER

    def generate(self, messages, num_predict=700, num_ctx=4096, json_mode=False):
        provider = self.get_provider()
        logger.info('Generating response using LLM provider=%s', provider)
        if provider == 'ollama':
            return self.call_ollama(messages, num_predict, num_ctx, json_mode)
        if provider == 'gemini':
            return self.call_gemini(messages, num_predict, json_mode)
        raise LLMServiceError('Unsupported LLM provider.')

    def call_ollama(self, messages, num_predict=700, num_ctx=4096, json_mode=False):
        payload = {'model': settings.OLLAMA_MODEL, 'messages': messages,
                   'stream': False, 'options': {'temperature': 0.0,
                   'num_ctx': num_ctx, 'num_predict': num_predict, 'seed': 42}}
        if json_mode:
            payload['format'] = 'json'
        try:
            response = requests.post(f'{settings.OLLAMA_BASE_URL}/api/chat',
                                     json=payload, timeout=(5, 300))
            response.raise_for_status()
            answer = response.json()['message']['content'].strip()
            if not answer:
                raise LLMServiceError('Ollama returned an empty response.')
            return answer
        except (requests.RequestException, KeyError, ValueError, TypeError, AttributeError):
            raise LLMServiceError('Ollama request or response failed.') from None

    def prepare_gemini_messages(self, messages):
        system_messages, contents = [], []
        for message in messages:
            role, content = message.get('role'), message.get('content')
            if not isinstance(content, str):
                raise ValueError('Message content must be text.')
            if not content.strip():
                continue
            if role == 'system':
                system_messages.append(content)
            elif role in ('user', 'assistant'):
                contents.append({'role': 'model' if role == 'assistant' else 'user',
                                 'parts': [{'text': content}]})
            else:
                raise ValueError('Unsupported message role.')
        if not contents:
            raise ValueError('At least one content message is required.')
        return system_messages, contents

    def log_gemini_error(self, response):
        # Never log raw provider messages: they may echo private inputs.
        known = {'INVALID_ARGUMENT', 'FAILED_PRECONDITION', 'PERMISSION_DENIED',
                 'UNAUTHENTICATED', 'RESOURCE_EXHAUSTED', 'NOT_FOUND',
                 'INTERNAL', 'UNAVAILABLE', 'DEADLINE_EXCEEDED', 'API_KEY_INVALID',
                 'API_KEY_SERVICE_BLOCKED', 'API_KEY_EXPIRED', 'API_KEY_NOT_FOUND',
                 'API_KEY_HTTP_REFERRER_BLOCKED', 'API_KEY_IP_ADDRESS_BLOCKED'}
        status, reasons = 'UNKNOWN', []
        try:
            error = response.json().get('error', {})
            if error.get('status') in known:
                status = error['status']
            for detail in error.get('details', []):
                if isinstance(detail, dict) and detail.get('reason') in known:
                    reasons.append(detail['reason'])
            message = str(error.get('message', '')).lower()
            # Classify common failures without printing the raw message.
            for phrase, label in [('api key not valid', 'INVALID_KEY'),
                                  ('api key expired', 'EXPIRED_KEY'),
                                  ('user location', 'LOCATION_RESTRICTION'),
                                  ('thought signature', 'THOUGHT_SIGNATURE'),
                                  ('response mime type', 'MIME_TYPE'),
                                  ('maxoutputtokens', 'OUTPUT_TOKEN_LIMIT')]:
                if phrase in message:
                    reasons.append(label)
        except (ValueError, TypeError, AttributeError):
            pass
        logger.warning('Gemini HTTP %s status=%s reasons=%s', response.status_code,
                       status, ','.join(reasons) or 'UNCLASSIFIED')

    def call_gemini(self, messages, num_predict=700, json_mode=False):
        api_key = settings.GEMINI_API_KEY.strip()
        model = settings.GEMINI_MODEL.strip()
        if not api_key or api_key.startswith(('"', "'")) or api_key.endswith(('"', "'")):
            raise LLMServiceError('Gemini API key missing or incorrectly quoted.')
        if not re.fullmatch(r'[a-zA-Z0-9._-]+', model):
            raise LLMServiceError('Invalid Gemini model name.')
        system_messages, contents = self.prepare_gemini_messages(messages)
        config = {'temperature': 0.0, 'maxOutputTokens': max(num_predict, 2048) if json_mode else num_predict}
        if json_mode:
            config['responseMimeType'] = 'application/json'
        payload = {'contents': contents, 'generationConfig': config}
        if system_messages:
            payload['systemInstruction'] = {'parts': [{'text': '\n\n'.join(system_messages)}]}
        headers = {'x-goog-api-key': api_key, 'Content-Type': 'application/json'}
        url = f'{settings.GEMINI_BASE_URL}/models/{model}:generateContent'
        for attempt in range(2):
            try:
                response = requests.post(url, headers=headers, json=payload,
                                         timeout=(5, 60), allow_redirects=False)
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 0:
                    time.sleep(1)
                    continue
                raise LLMServiceError('Gemini connection or timeout failure.') from None
            except requests.RequestException:
                raise LLMServiceError('Gemini communication failed.') from None
            if response.status_code == 200:
                break
            self.log_gemini_error(response)
            if response.status_code in (500, 502, 503, 504) and attempt == 0:
                time.sleep(1)
                continue
            raise LLMServiceError(f'Gemini API request failed with HTTP {response.status_code}.')
        try:
            result = response.json()
            candidates = result.get('candidates', [])
            if not candidates:
                raise LLMServiceError('Gemini returned no candidates.')
            candidate = candidates[0]
            if candidate.get('finishReason') != 'STOP':
                raise LLMServiceError('Gemini response did not complete normally.')
            answer = ''.join(p['text'] for p in candidate.get('content', {}).get('parts', [])
                             if isinstance(p.get('text'), str) and not p.get('thought', False)).strip()
            if not answer:
                raise LLMServiceError('Gemini returned an empty response.')
            usage = result.get('usageMetadata', {})
            logger.info('Gemini token usage: input=%s output=%s total=%s',
                        usage.get('promptTokenCount'), usage.get('candidatesTokenCount'), usage.get('totalTokenCount'))
            return answer
        except (KeyError, ValueError, TypeError, AttributeError, IndexError):
            raise LLMServiceError('Invalid response received from Gemini.') from None

llm_provider = LLMProvider()
