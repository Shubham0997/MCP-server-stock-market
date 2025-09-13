"""
Tool loader utility for the MCP Stock Market Server
"""
import json
from typing import List, Dict, Any
from src.config import TOOLS_FILE_PATH
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class ToolLoader:
    """Utility class for loading and managing tools"""
    
    def __init__(self, tools_file_path: str = TOOLS_FILE_PATH):
        """
        Initialize the tool loader
        
        Args:
            tools_file_path: Path to the tools JSON file
        """
        self.tools_file_path = tools_file_path
        self.tools = []
        self.load_tools()
    
    def load_tools(self) -> None:
        """Load tools from the JSON file"""
        try:
            with open(self.tools_file_path, "r") as f:
                data = json.load(f)
                self.tools = data.get("tools", [])
                logger.info(f"Loaded {len(self.tools)} tools from {self.tools_file_path}")
        except FileNotFoundError:
            logger.error(f"Tools file not found: {self.tools_file_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in tools file: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading tools: {e}")
            raise
    
    def get_tools(self) -> List[Dict[str, Any]]:
        """
        Get all available tools
        
        Returns:
            List of tool definitions
        """
        return self.tools
    
    def find_tool_by_name(self, tool_name: str) -> Dict[str, Any]:
        """
        Find a tool by its name
        
        Args:
            tool_name: Name of the tool to find
            
        Returns:
            Tool definition or None if not found
        """
        for tool in self.tools:
            if tool.get("name") == tool_name:
                return tool
        return None
    
    def find_tool_by_endpoint(self, endpoint: str) -> Dict[str, Any]:
        """
        Find a tool by its endpoint
        
        Args:
            endpoint: Endpoint of the tool to find
            
        Returns:
            Tool definition or None if not found
        """
        for tool in self.tools:
            if tool.get("endpoint") == endpoint:
                return tool
        return None
    
    def get_tool_names(self) -> List[str]:
        """
        Get list of all tool names
        
        Returns:
            List of tool names
        """
        return [tool.get("name") for tool in self.tools]
    
    def get_tool_endpoints(self) -> List[str]:
        """
        Get list of all tool endpoints
        
        Returns:
            List of tool endpoints
        """
        return [tool.get("endpoint") for tool in self.tools]
