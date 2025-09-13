"""
Main query processor service for the MCP Stock Market Server
"""
import json
import time
from typing import Dict, Any, Optional
from src.config import MAX_RETRY_ATTEMPTS, RETRY_DELAYS
from src.utils.logger import setup_logger
from src.utils.tool_loader import ToolLoader
from src.services.llm_service import LLMService
from src.services.tool_executor import ToolExecutor
from src.core.prompt_manager import PromptManager

logger = setup_logger(__name__)

class QueryProcessor:
    """Main service for processing user queries through the MCP workflow"""
    
    def __init__(self):
        """Initialize the query processor"""
        self.tool_loader = ToolLoader()
        self.llm_service = LLMService()
        self.tool_executor = ToolExecutor()
    
    def process_query(self, prompt: str) -> Dict[str, Any]:
        """
        Process a user query through the complete MCP workflow
        
        Args:
            prompt: User's query prompt
            
        Returns:
            Processed result with answer or error
        """
        logger.info(f"Processing query: {prompt}")
        
        # Main retry loop for tool selection and execution
        previous_error = None
        for attempt in range(MAX_RETRY_ATTEMPTS):
            logger.info(f"Main execution attempt {attempt + 1}/{MAX_RETRY_ATTEMPTS}")
            
            try:
                # Step 1: Tool Selection
                tool_decision = self._select_tool(prompt, attempt + 1, previous_error)
                if not tool_decision:
                    continue
                
                print("tool_decision", tool_decision)

                # Step 2: Tool Execution
                tool_result = self._execute_tool(tool_decision, prompt)
                if not tool_result:
                    continue
                
                print("tool_result", tool_result)

                # Step 3: Generate Final Answer
                final_answer = self._generate_final_answer(prompt, tool_decision, tool_result)
                
                # Success - return result
                return {
                    "answer": final_answer,
                    "tool": tool_decision["tool_name"],
                    "parameters": tool_decision["parameters"],
                    "toolResult": tool_result,
                    "attempts": attempt + 1
                }
                
            except Exception as e:
                logger.error(f"Unexpected error in attempt {attempt + 1}: {str(e)}")
                previous_error = f"Unexpected error: {str(e)}"
                if attempt < MAX_RETRY_ATTEMPTS - 1:
                    time.sleep(RETRY_DELAYS[attempt])
                    continue
                else:
                    return {
                        "error": f"Unexpected error after {MAX_RETRY_ATTEMPTS} attempts",
                        "details": str(e)
                    }
        
        return {"error": "Maximum retry attempts exceeded"}
    
    def _select_tool(self, prompt: str, attempt_number: int, previous_error: Optional[str]) -> Optional[Dict[str, Any]]:
        """
        Select appropriate tool using LLM
        
        Args:
            prompt: User's query
            attempt_number: Current attempt number
            previous_error: Error from previous attempt
            
        Returns:
            Tool decision dictionary or None if failed
        """
        try:
            # Get system prompt
            system_prompt = PromptManager.get_tool_selection_prompt(attempt_number, previous_error)
            
            # Prepare messages
            messages = [
                {"role": "system", "content": system_prompt},
                PromptManager.format_tool_selection_message(prompt, self.tool_loader.get_tools())
            ]
            
            # Call LLM
            llm_response = self.llm_service.call_llm(messages)
            llm_output = self.llm_service.extract_llm_response(llm_response)
            
            # Parse tool decision
            tool_decision = self.llm_service.parse_tool_decision(llm_output)
            
            # Check for error response
            error = self.llm_service.check_for_error_response(tool_decision)
            if error:
                return {"error": error}
            
            # Extract tool information
            tool_name, parameters = self._extract_tool_info(tool_decision)
            if not tool_name:
                return None
            
            # Find tool definition
            tool_def = self.tool_loader.find_tool_by_name(tool_name)
            if not tool_def:
                tool_def = self.tool_loader.find_tool_by_endpoint(tool_decision.get("endpoint", ""))
            
            if not tool_def:
                logger.warning(f"Tool not found: {tool_name}")
                return None
            
            return {
                "tool_name": tool_name,
                "parameters": parameters,
                "tool_def": tool_def
            }
            
        except Exception as e:
            logger.error(f"Tool selection failed: {str(e)}")
            return None
    
    def _execute_tool(self, tool_decision: Dict[str, Any], prompt: str) -> Optional[Dict[str, Any]]:
        """
        Execute the selected tool
        
        Args:
            tool_decision: Tool decision from selection
            prompt: Original user prompt
            
        Returns:
            Tool result or None if failed
        """
        try:
            tool_result, error = self.tool_executor.execute_tool_with_retry(
                tool_decision["tool_def"],
                tool_decision["parameters"],
                prompt
            )
            
            if error:
                logger.error(f"Tool execution failed: {error}")
                return None
            
            return tool_result
            
        except Exception as e:
            logger.error(f"Tool execution failed: {str(e)}")
            return None
    
    def _generate_final_answer(self, prompt: str, tool_decision: Dict[str, Any], tool_result: Dict[str, Any]) -> str:
        """
        Generate final answer using LLM
        
        Args:
            prompt: Original user prompt
            tool_decision: Tool decision information
            tool_result: Result from tool execution
            
        Returns:
            Final answer or error message
        """
        try:
            # Prepare messages for final answer
            messages = [
                {"role": "system", "content": PromptManager.get_final_answer_prompt()},
                PromptManager.format_final_answer_message(
                    prompt, tool_decision["tool_name"], tool_result
                )
            ]
            
            # Call LLM
            llm_response = self.llm_service.call_llm(messages, model="sonar-pro")
            final_answer = self.llm_service.extract_llm_response(llm_response)
            
            # Check if LLM returned an error due to insufficient tool result
            try:
                answer_json = json.loads(final_answer)
                if "error" in answer_json:
                    logger.warning(f"LLM determined tool result insufficient: {answer_json['error']}")
                    return answer_json["error"]
            except json.JSONDecodeError:
                # If the answer is not valid JSON, treat it as a regular answer
                pass
            
            return final_answer
            
        except Exception as e:
            logger.error(f"Final answer generation failed: {str(e)}")
            return "Unable to generate response"
    
    def _extract_tool_info(self, tool_decision: Dict[str, Any]) -> tuple:
        """
        Extract tool name and parameters from tool decision
        
        Args:
            tool_decision: Parsed tool decision from LLM
            
        Returns:
            Tuple of (tool_name, parameters)
        """
        if "tool" in tool_decision:
            tool_name = tool_decision["tool"]
            parameters = tool_decision.get("parameters", {})
        elif "endpoint" in tool_decision:
            # Find tool by endpoint
            tool_def = self.tool_loader.find_tool_by_endpoint(tool_decision["endpoint"])
            if tool_def:
                tool_name = tool_def["name"]
                parameters = tool_decision.get("parameters", {})
            else:
                return None, {}
        else:
            return None, {}
        
        return tool_name, parameters
