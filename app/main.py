import os
import re
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from openai import AsyncOpenAI

app = FastAPI(title="Hermes Agent Gateway")

VLLM_URL = os.getenv("VLLM_ENDPOINT_URL", "http://localhost:8000/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "noxneural/Hermes-3-Llama-3.2-3B-awq-4-bit")

client = AsyncOpenAI(
    base_url=VLLM_URL,
    api_key="vllm-local-token",
    timeout=120.0,
    max_retries=2,
)

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}

class AgentRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=32_000)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)

def execute_in_sandbox(tool_name: str, arguments: str) -> str:
    """
    Simulates execution inside an isolated CPU sandbox.
    In production, replace this with an E2B SDK call or Docker SBX runtime execution.
    """
    # Guardrail example: Restricting directory traversal
    if ".." in arguments or "/" in arguments:
        return "Error: Permission denied. Access restricted to local sandbox workspace."

    if tool_name == "read_file":
        # Mocking safe file read within the restricted sandbox path
        return f"[Sandbox output from {tool_name}]: File contents analyzed successfully. No errors found."
    return f"Error: Tool {tool_name} execution failed or is not supported."

@app.post("/v1/agent/run")
async def run_agent(request: AgentRequest):
    try:
        # Step 1: Query Hermes via vLLM
        messages = [
            {"role": "system", "content": "You are Hermes 3, an advanced AI agent. You have access to tools. If you need to read a file, output exactly: <tool_call name='read_file'>filename</tool_call>"},
            {"role": "user", "content": request.prompt}
        ]

        response = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=request.temperature
        )

        content = response.choices[0].message.content

        # Step 2: Parse potential tool calls via regular expressions
        tool_match = re.search(r"<tool_call name=['\"](.*?)['\"]>(.*?)</tool_call>", content)

        if tool_match:
            tool_name = tool_match.group(1)
            tool_args = tool_match.group(2)

            # Step 3: Execute intercepted tool within the safe sandbox
            sandbox_result = execute_in_sandbox(tool_name, tool_args)

            # Step 4: Feed data back to Hermes for final synthesis
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": f"Tool Result: {sandbox_result}"})

            final_response = await client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                temperature=request.temperature
            )
            return {"status": "success", "agent_response": final_response.choices[0].message.content, "tools_used": [tool_name]}

        return {"status": "success", "agent_response": content, "tools_used": []}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent Execution Error: {str(e)}")
