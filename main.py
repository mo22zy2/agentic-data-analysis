from fastapi import FastAPI, HTTPException

from agent import run_agent
from schema import AgentRequest

app = FastAPI()

@app.post("/analyze")
async def analyze(request: AgentRequest):

    try:
        result = await run_agent(
            question=request.question,
            metadata=request.metadata
        )

        return {
            "success": True,
            "result": result
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )