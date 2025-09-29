import ollama
import openai
from typing import List


class OllamaClient:
    """
    TODO

    See Also:
    - https://github.com/ollama/ollama-python
    """

    def __init__(self, host_url, model):
        self.client = ollama.AsyncClient(host=host_url)
        self.model = model

    async def _chat(self, messages, stream):
        response = await self.client.chat(
            model=self.model,
            messages=prune_message_dicts(messages),
            stream=stream,
        )
        return response

    async def chat(self, messages):
        response = await self._chat(messages, True)
        async for chunk in response:
            yield chunk["message"]["content"]

    async def chat_no_stream(self, messages):
        response = await self._chat(messages, False)
        return response["message"]["content"]


class AzureOpenAIClient:
    """
    TODO

    See Also:
    - https://github.com/openai/openai-python#microsoft-azure-openai
    - https://github.com/openai/openai-cookbook/blob/main/examples/azure/chat.ipynb
    """

    def __init__(self, endpoint, api_key, api_version, model):
        self.client = openai.AsyncAzureOpenAI(
            azure_endpoint=endpoint,
            api_key=api_key,
            api_version=api_version,
        )
        self.model = model

    async def _chat(self, messages, stream):
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=prune_message_dicts(messages),
                stream=stream,
            )
        except openai.BadRequestError as e:
            err = json.loads(e.response.text)
            if err["error"]["code"] == "content_filter":
                content_filter_result = err["error"]["innererror"]["content_filter_result"]
                for category, details in content_filter_result.items():
                    print(f"{category}:\n filtered={details['filtered']}\n severity={details['severity']}")
        return response

    async def chat(self, messages):
        response = await self._chat(messages, True)
        async for chunk in response:
            yield chunk.choices[0].delta.content or ""

    async def chat_no_stream(self, messages):
        response = await self._chat(messages, False)
        return response.choices[0].message.content or ""


message_dict_allowed = ["content", "role"]

def prune_message_dict(message: dict) -> dict:
    return {k:v for (k,v) in message.items() if k in message_dict_allowed}

def prune_message_dicts(messages: List[dict]) -> List[dict]:
    return [prune_message_dict(m) for m in messages]
