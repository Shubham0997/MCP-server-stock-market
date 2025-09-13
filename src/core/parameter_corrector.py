"""
Parameter correction utilities for the MCP Stock Market Server
"""
from typing import Dict, Any
from datetime import datetime
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class ParameterCorrector:
    """Utility class for correcting common parameter issues"""
    
    @staticmethod
    def correct_parameters(tool_def: Dict[str, Any], parameters: Dict[str, Any], 
                          validation_message: str, original_prompt: str) -> Dict[str, Any]:
        """
        Attempt to correct parameters based on validation failure
        
        Args:
            tool_def: Tool definition from tools.json
            parameters: Original parameters that failed validation
            validation_message: Message describing the validation failure
            original_prompt: Original user prompt
            
        Returns:
            Corrected parameters
        """
        corrected_parameters = parameters.copy()
        
        # Apply various correction strategies
        corrected_parameters = ParameterCorrector._correct_symbol_parameters(corrected_parameters)
        corrected_parameters = ParameterCorrector._correct_date_parameters(corrected_parameters)
        corrected_parameters = ParameterCorrector._correct_boolean_parameters(corrected_parameters)
        
        return corrected_parameters
    
    @staticmethod
    def _correct_symbol_parameters(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Correct symbol-related parameters"""
        corrected = parameters.copy()
        
        # Symbol parameter corrections
        if "symbol" in parameters:
            symbol = parameters["symbol"]
            
            # Try URL encoding for symbols with spaces
            if " " in symbol and "%" not in symbol:
                corrected["symbol"] = symbol.replace(" ", "%20")
                logger.info(f"Corrected symbol parameter: {symbol} -> {corrected['symbol']}")
            
            # Try uppercase conversion for symbols
            if symbol.islower():
                corrected["symbol"] = symbol.upper()
                logger.info(f"Corrected symbol case: {symbol} -> {corrected['symbol']}")
        
        # Index symbol parameter corrections
        if "indexSymbol" in parameters:
            index_symbol = parameters["indexSymbol"]
            
            # Try URL encoding for index symbols with spaces
            if " " in index_symbol and "%" not in index_symbol:
                corrected["indexSymbol"] = index_symbol.replace(" ", "%20")
                logger.info(f"Corrected indexSymbol parameter: {index_symbol} -> {corrected['indexSymbol']}")
            
            # Try uppercase conversion for index symbols
            if index_symbol.islower():
                corrected["indexSymbol"] = index_symbol.upper()
                logger.info(f"Corrected indexSymbol case: {index_symbol} -> {corrected['indexSymbol']}")
        
        # Commodity symbol parameter corrections
        if "commoditySymbol" in parameters:
            commodity_symbol = parameters["commoditySymbol"]
            
            # Try URL encoding for commodity symbols with spaces
            if " " in commodity_symbol and "%" not in commodity_symbol:
                corrected["commoditySymbol"] = commodity_symbol.replace(" ", "%20")
                logger.info(f"Corrected commoditySymbol parameter: {commodity_symbol} -> {corrected['commoditySymbol']}")
        
        return corrected
    
    @staticmethod
    def _correct_date_parameters(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Correct date-related parameters"""
        corrected = parameters.copy()
        
        # Date start parameter corrections
        if "dateStart" in parameters:
            date_str = parameters["dateStart"]
            corrected_date = ParameterCorrector._format_date(date_str)
            if corrected_date != date_str:
                corrected["dateStart"] = corrected_date
                logger.info(f"Corrected dateStart format: {date_str} -> {corrected_date}")
        
        # Date end parameter corrections
        if "dateEnd" in parameters:
            date_str = parameters["dateEnd"]
            corrected_date = ParameterCorrector._format_date(date_str)
            if corrected_date != date_str:
                corrected["dateEnd"] = corrected_date
                logger.info(f"Corrected dateEnd format: {date_str} -> {corrected_date}")
        
        return corrected
    
    @staticmethod
    def _correct_boolean_parameters(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Correct boolean-related parameters"""
        corrected = parameters.copy()
        
        # PreOpen parameter corrections
        if "preOpen" in parameters:
            pre_open = parameters["preOpen"]
            if isinstance(pre_open, str):
                corrected_value = ParameterCorrector._parse_boolean(pre_open)
                if corrected_value is not None:
                    corrected["preOpen"] = corrected_value
                    logger.info(f"Corrected preOpen boolean: {pre_open} -> {corrected_value}")
        
        # IsLatest parameter corrections
        if "isLatest" in parameters:
            is_latest = parameters["isLatest"]
            if isinstance(is_latest, str):
                corrected_value = ParameterCorrector._parse_boolean(is_latest)
                if corrected_value is not None:
                    corrected["isLatest"] = corrected_value
                    logger.info(f"Corrected isLatest boolean: {is_latest} -> {corrected_value}")
        
        return corrected
    
    @staticmethod
    def _format_date(date_str: str) -> str:
        """
        Format date string to YYYY-MM-DD format
        
        Args:
            date_str: Date string to format
            
        Returns:
            Formatted date string or original if formatting fails
        """
        if len(date_str) == 10 and date_str[4] == "-" and date_str[7] == "-":
            # Already in correct format
            return date_str
        
        # Try to parse and reformat
        try:
            # Try common date formats
            for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%m-%d-%Y"]:
                try:
                    parsed_date = datetime.strptime(date_str, fmt)
                    return parsed_date.strftime("%Y-%m-%d")
                except ValueError:
                    continue
        except Exception:
            pass
        
        return date_str
    
    @staticmethod
    def _parse_boolean(value: str) -> bool:
        """
        Parse string to boolean value
        
        Args:
            value: String value to parse
            
        Returns:
            Boolean value or None if parsing fails
        """
        if value.lower() in ["true", "1", "yes"]:
            return True
        elif value.lower() in ["false", "0", "no"]:
            return False
        return None
