from google import genai
from google.genai import types

from app.llm.errors import translated_errors
from app.llm.provider import ToolCall, ToolSpec, Usage


class GeminiAgentSession:
    def __init__(
        self, client: genai.Client, model: str, system: str, task: str, tools: list[ToolSpec]
    ) -> None:
        self.client = client
        self.model = model
        declarations = [
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description,
                parameters_json_schema=tool.parameters,
            )
            for tool in tools
        ]
        self.config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.1,
            tools=[types.Tool(function_declarations=declarations)],
            # Obliga a responder siempre con una herramienta; las ejecuta esta aplicación.
            tool_config=types.ToolConfig(
                function_calling_config=types.FunctionCallingConfig(mode="ANY")
            ),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        self.contents = [types.Content(role="user", parts=[types.Part(text=task)])]
        self.pending: list[ToolCall] = []

    def next_calls(self, results: list[dict] | None, usage: Usage) -> list[ToolCall]:
        if results:
            parts = [
                types.Part(
                    function_response=types.FunctionResponse(
                        id=call.id, name=call.name, response=result
                    )
                )
                for call, result in zip(self.pending, results, strict=True)
            ]
            self.contents.append(types.Content(role="user", parts=parts))

        with translated_errors():
            response = self.client.models.generate_content(
                model=self.model, contents=self.contents, config=self.config
            )
        counts = response.usage_metadata
        if counts:
            usage.input_tokens = counts.prompt_token_count
            usage.output_tokens = (counts.candidates_token_count or 0) + (
                counts.thoughts_token_count or 0
            )

        calls = response.function_calls or []
        if calls:
            # El turno se devuelve intacto: incluye firmas que el modelo exige recibir.
            self.contents.append(response.candidates[0].content)
        self.pending = [ToolCall(c.name, dict(c.args or {}), c.id) for c in calls]
        return self.pending
