#!/usr/bin/env python3
"""
Main entry point for the MCP Stock Market Server
"""
import uvicorn
from src.config import FASTAPI_HOST, FASTAPI_PORT
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

def main():
    """Main function to start the server"""
    logger.info("Starting MCP Stock Market Server...")
    logger.info(f"Server will be available at http://{FASTAPI_HOST}:{FASTAPI_PORT}")
    
    uvicorn.run(
        "src.api.server:app",
        host=FASTAPI_HOST,
        port=FASTAPI_PORT,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()
