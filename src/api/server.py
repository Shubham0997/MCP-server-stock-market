"""
FastAPI server for the MCP Stock Market Server
"""
from fastapi import FastAPI, Request
from src.services.query_processor import QueryProcessor
from src.utils.logger import setup_logger
from src.routes.zerodha import router as zerodha_router

logger = setup_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="MCP Stock Market Server",
    description="A fail-safe MCP server for stock market data queries with Zerodha integration",
    version="1.0.0"
)

# Include Zerodha routes
app.include_router(zerodha_router)

# Initialize query processor
query_processor = QueryProcessor()

@app.post("/query")
async def query(request: Request):
    """
    Process a user query through the MCP workflow
    
    Request body:
        prompt: User's query string
        
    Returns:
        JSON response with answer or error
    """
    try:
        # Parse request
        data = await request.json()
        prompt = data.get("prompt")
        
        if not prompt:
            return {"error": "Missing 'prompt' field in request body"}
        
        logger.info(f"Received user prompt: {prompt}")
        
        # Process query
        result = query_processor.process_query(prompt)
        
        logger.info(f"Query processing completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        return {"error": f"Internal server error: {str(e)}"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "MCP Stock Market Server"}

@app.get("/tools")
async def get_tools():
    """Get list of available tools"""
    try:
        tools = query_processor.tool_loader.get_tools()
        return {"tools": tools}
    except Exception as e:
        logger.error(f"Error getting tools: {str(e)}")
        return {"error": f"Failed to get tools: {str(e)}"}

if __name__ == "__main__":
    import uvicorn
    from src.config import FASTAPI_HOST, FASTAPI_PORT
    
    uvicorn.run(
        "src.api.server:app",
        host=FASTAPI_HOST,
        port=FASTAPI_PORT,
        reload=True
    )
