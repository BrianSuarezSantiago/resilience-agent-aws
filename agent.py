from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
from datetime import datetime, timezone
from strands import Agent, tool
from mcp.client.streamable_http import streamablehttp_client
from strands.tools.mcp import MCPClient
from strands.session.s3_session_manager import S3SessionManager
from strands.models import BedrockModel
from strands_tools import use_aws
from pathlib import Path
import logging
import uvicorn
import os
import boto3.session

class InvocationRequest(BaseModel): input: Dict[str, Any]
class InvocationResponse(BaseModel): output: Dict[str, Any]

# Configure the root strands logger
loggingLevel = logging.INFO
logging.getLogger("strands").setLevel(loggingLevel)
logging.getLogger().setLevel(loggingLevel)

# Add a handler to see the logs
logging.basicConfig(
    format="%(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler()]
)

app = FastAPI(title="Resilience Advisor", version="1.0.0")

# Set configs from environment variables or defaults
aws_profile = os.getenv("AWS_PROFILE", "AWS_PROFILE_HERE") # eg. "default"
aws_region = os.getenv("AWS_REGION", "AWS_REGION_HERE") # e.g. "us-east-1"
llm_model_profile = os.getenv("LLM_MODEL_PROFILE", "AWS_LLM_MODEL_PROFILE_HERE") # e.g. "us.anthropic.claude-sonnet-4-5-20250929-v1:0". Use the ARN or inference profile
bucket_name = os.getenv("S3_BUCKET_NAME", "AWS_S3_BUCKET_NAME_HERE") # e.g. "s3-bucket-for-agent-sessions"

# Configure boto3 session with AWS profile and region for all service calls
aws_session = boto3.session.Session(profile_name=aws_profile, region_name=aws_region)

# Load system prompt from external markdown file for easier maintenance
current_file = Path(__file__)
prompt_file = current_file.parent / "system_prompt.md" # Change the name if your prompt file is different

with open(prompt_file, 'r', encoding='utf-8') as f:
    SYSTEM_PROMPT = f.read()

bedrock_model = BedrockModel(
    model_id=llm_model_profile,
    temperature=0.1,
    boto_session=aws_session
)

# Initialize MCP client for AWS documentation knowledge base
aws_doc_mcp_client = MCPClient(lambda: streamablehttp_client("https://knowledge-mcp.global.api.aws"))

@tool
def obtain_resilience_score(critical_vulns: int, high_vulns: int, medium_vulns: int, low_vulns: int) -> str:
    """Calculates a letter grade based on the number of resilience issues in the workload. A workload with a low RTO/RPO will have more resilience issues than the same workload with a high RTO/RPO.

    Args:
        critical_vulns: the number of critical resilience issues in the workload
        high_vulns: the number of high severity resilience issues in the workload
        medium_vulns: the number of medium severity resilience issues in the workload
        low_vulns: the number of low severity resilience issues in the workload
    """
    # Score hierarchy: Critical issues = D, High = C, Medium = B, None = A
    if critical_vulns > 0:
        return "D"
    elif high_vulns > 0:
        return "C"
    elif medium_vulns > 0:
        return "B"
    else:
        return "A"


@app.post("/invocations", response_model=InvocationResponse)
async def invoke_agent(request: InvocationRequest):
    """
    Main endpoint for agent invocation.
    Receives workload parameters or user messages, manages session, and returns agent response.
    """
    prompt = {}
    response = {}

    try:
        # Extract workload identification tags
        tag_name = request.input.get("tag-name", "")
        tag_value = request.input.get("tag-value", "")

        # Extract Recovery Time Objective (RTO) and Recovery Point Objective (RPO)
        rto = request.input.get("RTO", "")
        rpo = request.input.get("RPO", "")

        # Build prompt from structured input or use raw message
        if tag_name and tag_value and rto and rpo:
            prompt = f"""
            The user workload is running in AWS and defined by the tag '{tag_name}' with tag value of '{tag_value}'.
            This workload has RTO of '{rto}' and RPO of '{rpo}'.
            """
        else:
            prompt = request.input.get("message", "")
        logging.info(f"Prompt: {prompt}")

        # Initialize S3-backed session manager for conversation persistence
        session_id = request.input.get("session-id", "")
        if not session_id:
            raise HTTPException(
                status_code=400,
                detail="No session-id found in input. Please provide a 'session-id' key in the input."
            )
        logging.info(f"SessionId: {session_id}")
        session_manager = S3SessionManager(
            session_id=session_id,
            bucket=bucket_name,
            prefix="prod"
        )

        # Initialize agent with AWS tools, resilience scoring, and documentation access
        with aws_doc_mcp_client:
            aws_doc_tools = aws_doc_mcp_client.list_tools_sync()
            agent = Agent(model=bedrock_model,
                            system_prompt=SYSTEM_PROMPT,
                            tools=[use_aws, obtain_resilience_score, aws_doc_tools],
                            session_manager=session_manager)

            result = agent(prompt)
            response = {
                "message": result.message,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "model": "strands-agent",
            }

        return InvocationResponse(output=response)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent processing failed: {str(e)}")


@app.get("/ping")
async def ping():
    """
    Health check endpoint for the API.
    Returns a simple status message if the service is running.
    """
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080) # Run the API on all interfaces, port 8080
