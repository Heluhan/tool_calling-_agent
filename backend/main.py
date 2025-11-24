from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Any
from agent import execute_agent

app = FastAPI(title="Smart Tool Calling Agent")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AgentRequest(BaseModel):
    query: str

class AgentResponse(BaseModel):
    thought: Optional[str] = None
    tool_used: Optional[str] = None
    tool_input: Optional[Any] = None
    output: str

@app.post("/api/agent-execute", response_model=AgentResponse)
async def run_agent(request: AgentRequest):
    try:
        result = await execute_agent(request.query)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

