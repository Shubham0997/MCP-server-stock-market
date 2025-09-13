"""
Validation utilities for the MCP Stock Market Server
"""
from typing import Tuple, Any, Dict
from src.utils.logger import setup_logger
from src.config import ERROR_KEYS

logger = setup_logger(__name__)

class ToolResultValidator:
    """Validator for tool execution results"""
    
    @staticmethod
    def validate_tool_result(tool_result: Any, tool_name: str) -> Tuple[bool, str]:
        """
        Validate if the tool result is meaningful and not empty/null
        
        Args:
            tool_result: The result from tool execution
            tool_name: Name of the tool that was executed
            
        Returns:
            Tuple of (is_valid, validation_message)
        """
        if tool_result is None:
            return False, "Tool returned None"
        
        if isinstance(tool_result, dict):
            # Check for empty dict
            if not tool_result:
                return False, "Tool returned empty dictionary"
            
            # Check for error indicators
            for key in ERROR_KEYS:
                if key in tool_result and tool_result[key]:
                    # Special handling for 'message' key - check if it's actually an error
                    if key == 'message':
                        message = tool_result[key]
                        # If message contains error-like words, treat as error
                        error_indicators = ['error', 'failed', 'invalid', 'not found', 'unauthorized', 'forbidden']
                        if any(indicator in message.lower() for indicator in error_indicators):
                            return False, f"Tool returned error: {message}"
                        # Otherwise, message is likely informational (success)
                        continue
                    # Special handling for 'status' key - check if it's actually an error
                    elif key == 'status':
                        status = tool_result[key]
                        # If status is 'success', it's not an error
                        if status == 'success':
                            continue
                        # If status is 'error' or other error-like values, treat as error
                        error_statuses = ['error', 'failed', 'invalid', 'unauthorized', 'forbidden']
                        if status.lower() in error_statuses:
                            return False, f"Tool returned error status: {status}"
                        # Otherwise, continue checking other keys
                        continue
                    else:
                        return False, f"Tool returned error: {tool_result[key]}"
            
            # Check for specific tool result patterns
            if tool_name.startswith('get_equity_') or tool_name.startswith('get_index_'):
                # For equity/index tools, check if we have meaningful data
                if 'data' in tool_result and (not tool_result['data'] or len(tool_result['data']) == 0):
                    return False, "Tool returned empty data array"
                if 'symbol' in tool_result and not tool_result['symbol']:
                    return False, "Tool returned empty symbol"
        
        elif isinstance(tool_result, list):
            if len(tool_result) == 0:
                return False, "Tool returned empty list"
        
        elif isinstance(tool_result, str):
            if not tool_result.strip():
                return False, "Tool returned empty string"
        
        return True, "Tool result is valid"

class ParameterValidator:
    """Validator for tool parameters"""
    
    @staticmethod
    def validate_required_parameters(tool_def: Dict[str, Any], parameters: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate that all required parameters are provided
        
        Args:
            tool_def: Tool definition from tools.json
            parameters: Parameters provided by the user
            
        Returns:
            Tuple of (is_valid, validation_message)
        """
        required_params = tool_def.get("parameters", {}).get("required", [])
        
        for param in required_params:
            if param not in parameters:
                return False, f"Missing required parameter: {param}"
            if parameters[param] is None or parameters[param] == "":
                return False, f"Required parameter '{param}' is empty"
        
        return True, "All required parameters are provided"
    
    @staticmethod
    def validate_parameter_types(tool_def: Dict[str, Any], parameters: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate parameter types according to tool definition
        
        Args:
            tool_def: Tool definition from tools.json
            parameters: Parameters provided by the user
            
        Returns:
            Tuple of (is_valid, validation_message)
        """
        param_definitions = tool_def.get("parameters", {}).get("properties", {})
        
        for param_name, param_value in parameters.items():
            if param_name in param_definitions:
                param_def = param_definitions[param_name]
                param_type = param_def.get("type")
                
                if param_type == "boolean" and not isinstance(param_value, bool):
                    if isinstance(param_value, str):
                        if param_value.lower() not in ["true", "false", "1", "0", "yes", "no"]:
                            return False, f"Invalid boolean value for parameter '{param_name}': {param_value}"
                    else:
                        return False, f"Parameter '{param_name}' should be boolean, got {type(param_value)}"
                
                elif param_type == "string" and not isinstance(param_value, str):
                    return False, f"Parameter '{param_name}' should be string, got {type(param_value)}"
        
        return True, "All parameter types are valid"
