"""
Zerodha Kite Connect Authentication Service
This service handles the OAuth 2.0 flow for Zerodha authentication
"""
import hashlib
import requests
from typing import Dict, Any
from src.config import (
    ZERODHA_API_KEY, 
    ZERODHA_API_SECRET, 
    ZERODHA_REDIRECT_URL
)
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class ZerodhaAuthService:
    """
    Handles Zerodha authentication using OAuth 2.0 flow
    
    The authentication process works like this:
    1. User clicks "Login with Zerodha" 
    2. We redirect them to Zerodha's login page
    3. User logs in on Zerodha's website
    4. Zerodha redirects back to our app with a "request_token"
    5. We exchange the request_token for an "access_token"
    6. We can now make API calls using the access_token
    """
    
    # Singleton instance
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ZerodhaAuthService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize the authentication service (singleton pattern)"""
        if self._initialized:
            return
            
        self.api_key = ZERODHA_API_KEY
        self.api_secret = ZERODHA_API_SECRET
        self.redirect_url = ZERODHA_REDIRECT_URL
        
        # Session data
        self.access_token = None
        self.public_token = None
        self.user_id = None
        self.login_time = None
        
        # Zerodha API endpoints
        self.base_url = "https://api.kite.trade"
        self.login_url = "https://kite.trade/connect/login"
        
        if not self.api_key or not self.api_secret:
            logger.warning("Zerodha API credentials not configured")
        
        self._initialized = True
    
    def get_login_url(self) -> str:
        """
        Step 1: Generate the URL where users will log into Zerodha
        
        This URL takes users to Zerodha's login page with our API key
        """
        if not self.api_key:
            logger.error("Zerodha API key not configured")
            raise ValueError("Zerodha API key not configured. Please add ZERODHA_API_KEY to your .env file")
        
        # Build the login URL with our API key
        login_url = f"{self.login_url}?api_key={self.api_key}&v=3"
        logger.info(f"Generated login URL: {login_url}")
        return login_url
    
    def exchange_request_token(self, request_token: str) -> Dict[str, Any]:
        """
        Step 2: Exchange the request_token for an access_token
        
        After user logs in, Zerodha gives us a request_token.
        We need to exchange this for an access_token that we can use for API calls.
        """
        if not self.api_key or not self.api_secret:
            raise ValueError("Zerodha API credentials not configured")
        
        # Step 2a: Generate a checksum for security
        # This is required by Zerodha to verify the request is legitimate
        checksum_string = f"{self.api_key}{request_token}{self.api_secret}"
        checksum = hashlib.sha256(checksum_string.encode()).hexdigest()
        
        # Step 2b: Prepare the data to send to Zerodha
        data = {
            "api_key": self.api_key,
            "request_token": request_token,
            "checksum": checksum
        }
        
        # Step 2c: Make the API call to exchange tokens
        url = f"{self.base_url}/session/token"
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        
        try:
            logger.info("Exchanging request token for access token")
            response = requests.post(url, data=data, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            
            if result.get("status") == "success":
                # Store all session data for future use
                self.access_token = result["data"]["access_token"]
                self.public_token = result["data"]["public_token"]
                self.user_id = result["data"]["user_id"]
                self.login_time = result["data"]["login_time"]
                
                logger.info("Successfully exchanged request token for access token")
                logger.info(f"Stored session data - User ID: {self.user_id}, Login Time: {self.login_time}")
                return result["data"]
            else:
                error_msg = result.get("message", "Unknown error")
                logger.error(f"Token exchange failed: {error_msg}")
                raise Exception(f"Token exchange failed: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed during token exchange: {str(e)}")
            raise Exception(f"Token exchange request failed: {str(e)}")
    
    def get_auth_header(self) -> Dict[str, str]:
        """
        Step 3: Get the authorization header for API calls
        
        Once we have an access_token, we need to include it in all API requests
        """
        if not self.access_token:
            raise ValueError("No access token available. Please authenticate first.")
        
        return {
            "Authorization": f"token {self.api_key}:{self.access_token}",
            "Content-Type": "application/json"
        }
    
    def get_user_profile(self) -> Dict[str, Any]:
        """
        Step 4: Example API call - Get user profile
        
        This shows how to make an authenticated API call to Zerodha
        """
        if not self.access_token:
            raise ValueError("No access token available. Please authenticate first.")
        
        url = f"{self.base_url}/user/profile"
        headers = self.get_auth_header()
        
        try:
            logger.info("Fetching user profile")
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("status") == "success":
                logger.info("Successfully fetched user profile")
                return result["data"]
            else:
                error_msg = result.get("message", "Unknown error")
                logger.error(f"Failed to fetch user profile: {error_msg}")
                raise Exception(f"Failed to fetch user profile: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed while fetching user profile: {str(e)}")
            raise Exception(f"User profile request failed: {str(e)}")
    
    def is_authenticated(self) -> bool:
        """Check if user is currently authenticated"""
        return self.access_token is not None
    
    def get_session_info(self) -> Dict[str, Any]:
        """Get current session information"""
        if not self.is_authenticated():
            return {"authenticated": False}
        
        return {
            "authenticated": True,
            "user_id": self.user_id,
            "login_time": self.login_time,
            "access_token": self.access_token[:10] + "..." if self.access_token else None,  # Show only first 10 chars for security
            "public_token": self.public_token[:10] + "..." if self.public_token else None
        }
