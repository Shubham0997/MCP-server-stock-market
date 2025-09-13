"""
Tool execution service for the MCP Stock Market Server
"""
import json
import time
import requests
import webbrowser
from typing import Dict, Any, Tuple, Optional
import os

# Get config values directly to avoid circular imports
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8000")
MAX_RETRY_ATTEMPTS = int(os.getenv("MAX_RETRY_ATTEMPTS", "3"))
RETRY_DELAYS = [int(x) for x in os.getenv("RETRY_DELAYS", "1,2,4").split(",")]
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))

from src.core.validator import ToolResultValidator
from src.core.parameter_corrector import ParameterCorrector
from src.utils.logger import setup_logger



logger = setup_logger(__name__)

class ToolExecutor:
    """Service for executing MCP tools with retry logic and parameter correction"""
    
    def __init__(self):
        """Initialize the tool executor"""
        self.mcp_server_url = MCP_SERVER_URL
        self.timeout = REQUEST_TIMEOUT
        

    
    def execute_tool_with_retry(self, tool_def: Dict[str, Any], parameters: Dict[str, Any], 
                               original_prompt: str, max_attempts: int = MAX_RETRY_ATTEMPTS) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Execute a tool with retry logic and parameter correction
        
        Args:
            tool_def: Tool definition from tools.json
            parameters: Parameters for the tool
            original_prompt: Original user prompt
            max_attempts: Maximum number of retry attempts
            
        Returns:
            Tuple of (tool_result, error_message)
        """
        for attempt in range(max_attempts):
            logger.info(f"Tool execution attempt {attempt + 1}/{max_attempts}")
            
            try:
                # Check if this is an internal tool that should be called directly
                if self._is_internal_tool(tool_def['name']):
                    logger.info(f"Executing internal tool: {tool_def['name']}")
                    tool_response = self._execute_internal_tool(tool_def, parameters)
                else:
                    # Build endpoint URL for external tools
                    url = self._build_tool_url(tool_def, parameters)
                    logger.info(f"Executing external tool: {tool_def['name']} with URL: {url}")
                    
                    # Execute tool
                    tool_response = self._make_tool_request(tool_def, url, parameters)
                
                if tool_response is None:
                    if attempt < max_attempts - 1:
                        time.sleep(RETRY_DELAYS[attempt])
                        continue
                    else:
                        return None, "Tool request failed"
                
                # Validate result
                is_valid, validation_message = ToolResultValidator.validate_tool_result(
                    tool_response, tool_def['name']
                )
                
                if is_valid:
                    logger.info(f"Tool execution successful on attempt {attempt + 1}")
                    return tool_response, None
                else:
                    logger.warning(f"Tool validation failed: {validation_message}")
                    
                    if attempt < max_attempts - 1:
                        # Try to correct parameters and retry
                        corrected_parameters = ParameterCorrector.correct_parameters(
                            tool_def, parameters, validation_message, original_prompt
                        )
                        if corrected_parameters != parameters:
                            logger.info("Attempting with corrected parameters")
                            parameters = corrected_parameters
                        
                        time.sleep(RETRY_DELAYS[attempt])
                    else:
                        return None, f"Tool validation failed after {max_attempts} attempts: {validation_message}"
                        
            except Exception as e:
                logger.error(f"Tool execution error on attempt {attempt + 1}: {str(e)}")
                if attempt < max_attempts - 1:
                    time.sleep(RETRY_DELAYS[attempt])
                else:
                    return None, f"Tool execution failed after {max_attempts} attempts: {str(e)}"
        
        return None, "Maximum retry attempts exceeded"
    
    def _is_internal_tool(self, tool_name: str) -> bool:
        """
        Check if a tool should be executed internally (direct function call)
        instead of making an HTTP request
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            True if tool should be executed internally
        """
        # All tools are now external - Zerodha runs on Node.js server
        internal_tools = []
        return tool_name in internal_tools
    
    def _execute_internal_tool(self, tool_def: Dict[str, Any], parameters: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Execute internal tools by calling functions directly
        
        Args:
            tool_def: Tool definition
            parameters: Tool parameters
            
        Returns:
            Tool response or None if execution failed
        """
        # No internal tools - all tools are external
        logger.warning(f"No internal tools configured: {tool_def['name']}")
        return None
    

    
    def _build_tool_url(self, tool_def: Dict[str, Any], parameters: Dict[str, Any]) -> str:
        """
        Build the complete URL for tool execution
        
        Args:
            tool_def: Tool definition
            parameters: Tool parameters
            
        Returns:
            Complete URL for tool execution
        """
        # Route tools based on their type
        # - NSE API tools run on port 3000
        # - Zerodha tools run on port 3001 (Node.js server)
        if tool_def['name'].startswith('zerodha_'):
            # Zerodha tools use port 3001
            url = f"http://localhost:3001{tool_def['endpoint']}"
        else:
            # NSE API tools use port 3000
            url = f"http://localhost:3000{tool_def['endpoint']}"
        
        # Replace URL parameters
        if "{symbol}" in url and "symbol" in parameters:
            url = url.replace("{symbol}", parameters["symbol"])
        if "{indexSymbol}" in url and "indexSymbol" in parameters:
            url = url.replace("{indexSymbol}", parameters["indexSymbol"])
        if "{commoditySymbol}" in url and "commoditySymbol" in parameters:
            url = url.replace("{commoditySymbol}", parameters["commoditySymbol"])
        if "{variety}" in url and "variety" in parameters:
            url = url.replace("{variety}", parameters["variety"])
        if "{segment}" in url and "segment" in parameters:
            url = url.replace("{segment}", parameters["segment"])
        if "{order_id}" in url and "order_id" in parameters:
            url = url.replace("{order_id}", parameters["order_id"])
        
        return url
    
    def _make_tool_request(self, tool_def: Dict[str, Any], url: str, parameters: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        Make the actual HTTP request to the MCP server
        
        Args:
            tool_def: Tool definition
            url: Complete URL for the request
            parameters: Tool parameters to send in request body
            
        Returns:
            Tool response or None if request failed
        """
        try:
            # Prepare request data
            request_data = {}
            if parameters and tool_def["method"] in ["POST", "PUT", "PATCH"]:
                request_data = parameters
            
            logger.info(f"Making {tool_def['method']} request to {url}")
            logger.info(f"Request data: {request_data}")
            
            response = requests.request(
                method=tool_def["method"],
                url=url,
                json=request_data if request_data else None,
                timeout=self.timeout
            )
            
            if response.status_code != 200:
                logger.warning(f"Tool returned status code: {response.status_code}")
                return None
            
            result = response.json()
            
            # Special handling for zerodha_login tool - open browser automatically
            if tool_def['name'] == 'zerodha_login' and result.get('status') == 'success':
                login_url = result.get('data', {}).get('login_url')
                if login_url:
                    logger.info(f"Opening browser for Zerodha login: {login_url}")
                    try:
                        webbrowser.open(login_url)
                        logger.info("Browser opened successfully for Zerodha login")
                        # Add a note to the response about browser opening
                        result['message'] = f"{result.get('message', '')} Browser opened automatically for login."
                    except Exception as e:
                        logger.warning(f"Failed to open browser: {str(e)}")
                        logger.info(f"Please manually open this URL: {login_url}")
                        result['message'] = f"{result.get('message', '')} Please manually open: {login_url}"
            
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Tool request failed: {str(e)}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse tool response: {str(e)}")
            return None
