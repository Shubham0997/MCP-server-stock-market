"""
LLM service for communicating with Perplexity API
"""
import json
import requests
from typing import Dict, Any, Optional
from src.config import PERPLEXITY_API_URL, PERPLEXITY_API_KEY, REQUEST_TIMEOUT
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class LLMService:
    """Service for communicating with the Perplexity LLM API"""
    
    def __init__(self):
        """Initialize the LLM service"""
        if not PERPLEXITY_API_KEY:
            raise ValueError("PERPLEXITY_API_KEY environment variable is required")
        
        self.api_url = PERPLEXITY_API_URL
        self.api_key = PERPLEXITY_API_KEY
        self.timeout = REQUEST_TIMEOUT
    
    def call_llm(self, messages: list, model: str = "sonar", disable_search: bool = True) -> Dict[str, Any]:
        """
        Make a call to the Perplexity LLM API
        
        Args:
            messages: List of message objects for the conversation
            model: Model to use for the request
            disable_search: Whether to disable search
            
        Returns:
            Response from the LLM API
            
        Raises:
            Exception: If the API call fails
        """
        payload = {
            "model": model,
            "messages": messages,
            "disable_search": disable_search
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            logger.info(f"Making LLM API call with model: {model}")
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            result = response.json()
            
            logger.info("LLM API call successful")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"LLM API call failed: {str(e)}")
            raise Exception(f"LLM API call failed: {str(e)}")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM API response: {str(e)}")
            raise Exception(f"Failed to parse LLM API response: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in LLM API call: {str(e)}")
            raise
    
    def extract_llm_response(self, api_response: Dict[str, Any]) -> str:
        """
        Extract the content from the LLM API response
        
        Args:
            api_response: Response from the LLM API
            
        Returns:
            Extracted content string
            
        Raises:
            Exception: If the response format is invalid
        """
        try:
            if "choices" in api_response and len(api_response["choices"]) > 0:
                return api_response["choices"][0]["message"]["content"]
            else:
                raise Exception("Invalid response format: no choices found")
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to extract LLM response: {str(e)}")
            raise Exception(f"Failed to extract LLM response: {str(e)}")
    
    def parse_tool_decision(self, llm_output: str) -> Dict[str, Any]:
        """
        Parse the LLM output to extract tool decision
        
        Args:
            llm_output: Raw output from the LLM
            
        Returns:
            Parsed tool decision dictionary
            
        Raises:
            Exception: If parsing fails
        """
        try:
            return json.loads(llm_output)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM output as JSON: {str(e)}")
            raise Exception(f"Failed to parse LLM output as JSON: {str(e)}")
    
    def check_for_error_response(self, tool_decision: Dict[str, Any]) -> Optional[str]:
        """
        Check if the tool decision contains an error response
        
        Args:
            tool_decision: Parsed tool decision
            
        Returns:
            Error message if present, None otherwise
        """
        if "error" in tool_decision:
            return tool_decision["error"]
        return None
