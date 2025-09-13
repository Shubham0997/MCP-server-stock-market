"""
Prompt management utilities for the MCP Stock Market Server
"""
from typing import Optional

class PromptManager:
    """Utility class for managing LLM prompts and system messages"""
    
    @staticmethod
    def get_tool_selection_prompt(attempt_number: int = 1, previous_error: Optional[str] = None) -> str:
        """
        Get enhanced system prompt for tool selection with retry context
        
        Args:
            attempt_number: Current attempt number
            previous_error: Error from previous attempt
            
        Returns:
            Formatted system prompt
        """
        base_prompt = """You are a financial tool selector. You can ONLY use the provided financial tools. Use the tool only and not the LLM to answer the user's question. If the user asks about non-financial topics (like weather, sports, etc.), respond with JSON: {"error": "This is a financial assistant. I can only help with financial queries using the available tools."}. For financial queries, select the appropriate tool and return JSON format: {"tool": "tool_name", "parameters": {}} or {"endpoint": "/path", "method": "GET", "parameters": {}}. Make sure that parameters and endpoints are URL encoded, like for NIFTY 50, the symbol should be NIFTY%2050.

IMPORTANT PARAMETER GUIDELINES:
- Symbol parameters should be in UPPERCASE (e.g., "RELIANCE", "NIFTY 50")
- For symbols with spaces, use URL encoding (e.g., "NIFTY%2050" for "NIFTY 50")
- Date parameters must be in YYYY-MM-DD format
- Boolean parameters should be true/false (not strings)
- Ensure all required parameters are provided"""
        
        if attempt_number > 1:
            enhanced_prompt = base_prompt + f"\n\nRETRY ATTEMPT #{attempt_number}: "
            if previous_error:
                enhanced_prompt += f"The previous attempt failed with: {previous_error}. "
                enhanced_prompt += "Please analyze the error and correct the parameters accordingly. "
                
                # Add specific guidance based on error type
                if "empty" in previous_error.lower():
                    enhanced_prompt += "The tool returned empty results, which usually means incorrect parameters. "
                if "symbol" in previous_error.lower():
                    enhanced_prompt += "Check symbol format and case sensitivity. "
                if "date" in previous_error.lower():
                    enhanced_prompt += "Ensure dates are in YYYY-MM-DD format. "
                if "not found" in previous_error.lower():
                    enhanced_prompt += "Verify the tool name or endpoint is correct. "
            
            enhanced_prompt += "Pay extra attention to parameter format and ensure all required parameters are provided correctly."
            return enhanced_prompt
        
        return base_prompt
    
    @staticmethod
    def get_final_answer_prompt() -> str:
        """
        Get system prompt for final answer generation
        
        Returns:
            System prompt for final answer generation
        """
        return """You are a helpful financial assistant. Your response should only be in JSON format. 

IMPORTANT: If the tool result is insufficient to properly answer the user's question (e.g., empty data, missing information, or the result doesn't contain what the user asked for), return an error response in this format:
{"error": "The tool result is insufficient to answer your question. Please try rephrasing your query or use a different approach."}

Only provide a proper answer if the tool result contains sufficient and relevant information to address the user's question."""
    
    @staticmethod
    def format_tool_selection_message(prompt: str, tools: list) -> dict:
        """
        Format message for tool selection
        
        Args:
            prompt: User's original prompt
            tools: List of available tools
            
        Returns:
            Formatted message for LLM
        """
        return {
            "role": "user",
            "content": f'{{"prompt": "{prompt}", "tools": {tools}}}'
        }
    
    @staticmethod
    def format_final_answer_message(prompt: str, tool_name: str, tool_result: dict) -> dict:
        """
        Format message for final answer generation
        
        Args:
            prompt: User's original prompt
            tool_name: Name of the tool used
            tool_result: Result from tool execution
            
        Returns:
            Formatted message for LLM
        """
        return {
            "role": "user",
            "content": f"{prompt}\n\nTool used: {tool_name}. Result: {tool_result}"
        }
