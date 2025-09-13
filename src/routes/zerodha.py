"""
FastAPI routes for Zerodha Kite Connect authentication
"""
import webbrowser
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse, JSONResponse
from typing import Dict, Any
from src.services.zerodha_auth import ZerodhaAuthService
from src.services.zerodha_trading import ZerodhaTradingService
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

# Create router
router = APIRouter(prefix="/zerodha", tags=["Zerodha Authentication"])

# Initialize services
zerodha_auth = ZerodhaAuthService()
zerodha_trading = ZerodhaTradingService()

@router.get("/login")
async def login():
    """
    Redirect user to Zerodha Kite login page
    
    This endpoint generates the login URL and redirects users to Zerodha's login page
    """
    try:
        login_url = zerodha_auth.get_login_url()
        logger.info("Redirecting user to Zerodha login")
        return RedirectResponse(url=login_url)
    except Exception as e:
        logger.error(f"Failed to generate login URL: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate login URL: {str(e)}")

@router.get("/callback")
async def callback(request: Request):
    """
    Handle redirect from Zerodha after successful login
    
    This endpoint receives the callback from Zerodha with the request_token
    and exchanges it for an access_token
    """
    try:

        print("Received callback")
        # Get query parameters from the callback URL
        action = request.query_params.get("action")
        status = request.query_params.get("status")
        request_token = request.query_params.get("request_token")
        error = request.query_params.get("error")
        
        logger.info(f"Received callback - action: {action}, status: {status}")
        
        # Handle different callback scenarios
        if action == "login":
            if status == "success" and request_token:
                # Exchange request token for access token
                try:
                    session_data = zerodha_auth.exchange_request_token(request_token)
                    logger.info("Successfully authenticated with Zerodha")
                    
                    # Print tokens for debugging
                    access_token = session_data.get("access_token")
                    public_token = session_data.get("public_token")
                    user_id = session_data.get("user_id")
                    login_time = session_data.get("login_time")
                    
                    logger.info(f"🔑 Access Token: {access_token}")
                    logger.info(f"🔐 Public Token: {public_token}")
                    logger.info(f"👤 User ID: {user_id}")
                    logger.info(f"⏰ Login Time: {login_time}")
                    
                    # Store tokens in the auth service for future use
                    zerodha_auth.access_token = access_token
                    zerodha_auth.public_token = public_token
                    zerodha_auth.user_id = user_id
                    zerodha_auth.login_time = login_time
                    
                    logger.info("✅ Tokens stored successfully for future API calls")
                    
                    return JSONResponse(content={
                        "status": "success",
                        "message": "Successfully authenticated with Zerodha",
                        "data": {
                            "access_token": access_token,
                            "public_token": public_token,
                            "login_time": login_time,
                            "user_id": user_id
                        }
                    })
                    
                except Exception as e:
                    logger.error(f"Token exchange failed: {str(e)}")
                    return JSONResponse(
                        status_code=400,
                        content={
                            "status": "error",
                            "message": f"Authentication failed: {str(e)}"
                        }
                    )
            elif status == "failure":
                error_msg = error or "Login failed"
                logger.error(f"Login failed: {error_msg}")
                return JSONResponse(
                    status_code=400,
                    content={
                        "status": "error",
                        "message": f"Login failed: {error_msg}"
                    }
                )
            else:
                logger.error("Invalid callback parameters")
                return JSONResponse(
                    status_code=400,
                    content={
                        "status": "error",
                        "message": "Invalid callback parameters"
                    }
                )
        
        elif action == "logout":
            if status == "success":
                logger.info("User logged out successfully")
                return JSONResponse(content={
                    "status": "success",
                    "message": "Logged out successfully"
                })
            else:
                error_msg = error or "Logout failed"
                logger.error(f"Logout failed: {error_msg}")
                return JSONResponse(
                    status_code=400,
                    content={
                        "status": "error",
                        "message": f"Logout failed: {error_msg}"
                    }
                )
        
        else:
            logger.error(f"Unknown action: {action}")
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": f"Unknown action: {action}"
                }
            )
            
    except Exception as e:
        logger.error(f"Callback processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Callback processing failed: {str(e)}")

@router.get("/profile")
async def get_profile():
    """
    Fetch user profile using current access token
    
    This endpoint returns the user's profile information from Zerodha
    """
    try:
        if not zerodha_auth.is_authenticated():
            raise HTTPException(status_code=401, detail="Not authenticated. Please login first.")
        
        profile_data = zerodha_auth.get_user_profile()
        logger.info("Successfully fetched user profile")
        
        return JSONResponse(content={
            "status": "success",
            "message": "User profile fetched successfully",
            "data": profile_data
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch user profile: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch user profile: {str(e)}")

@router.get("/status")
async def auth_status():
    """
    Check authentication status
    
    This endpoint returns whether the user is currently authenticated
    """
    try:
        session_info = zerodha_auth.get_session_info()
        
        return JSONResponse(content={
            "status": "success",
            "data": session_info
        })
        
    except Exception as e:
        logger.error(f"Failed to check auth status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to check auth status: {str(e)}")

@router.get("/session")
async def get_session():
    """
    Get detailed session information
    
    This endpoint returns detailed session information including user ID and login time
    """
    try:
        session_info = zerodha_auth.get_session_info()
        
        return JSONResponse(content={
            "status": "success",
            "message": "Session information retrieved successfully",
            "data": session_info
        })
        
    except Exception as e:
        logger.error(f"Failed to get session info: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get session info: {str(e)}")

@router.get("/mf/holdings")
async def get_mf_holdings():
    """
    Get user's mutual fund holdings
    
    This endpoint returns the user's mutual fund portfolio with details like
    folio number, quantity, average price, current value, and P&L
    """
    try:
        if not zerodha_auth.is_authenticated():
            raise HTTPException(status_code=401, detail="Not authenticated. Please login first.")
        
        holdings_data = zerodha_trading.get_mutual_fund_holdings()
        logger.info("Successfully fetched mutual fund holdings")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Mutual fund holdings retrieved successfully",
            "data": holdings_data
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch mutual fund holdings: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch mutual fund holdings: {str(e)}")

@router.get("/orders")
async def get_orders():
    """
    Get all orders for the current day
    
    This endpoint returns all orders for the day including open, pending, and executed ones.
    Orders are transient and only live for a day in the system.
    """
    print("Getting orders")
    try:
        if not zerodha_auth.is_authenticated():
            raise HTTPException(status_code=401, detail="Not authenticated. Please login first.")
        
        orders_data = zerodha_trading.get_orders()
        logger.info("Successfully fetched orders")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Orders retrieved successfully",
            "data": orders_data
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch orders: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch orders: {str(e)}")

@router.get("/orders/{order_id}")
async def get_order_history(order_id: str):
    """
    Get the complete history of an order
    
    This endpoint returns all the stages an order went through from placement to completion
    """
    print("Getting order history")
    try:
        if not zerodha_auth.is_authenticated():
            raise HTTPException(status_code=401, detail="Not authenticated. Please login first.")
        
        order_history_data = zerodha_trading.get_order_history(order_id)
        logger.info(f"Successfully fetched order history for order ID: {order_id}")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Order history retrieved successfully",
            "data": order_history_data
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch order history: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch order history: {str(e)}")

@router.get("/trades")
async def get_trades():
    """
    Get all trades for the current day
    
    This endpoint returns a list of all trades generated by all executed orders for the day
    """
    print("Getting trades")
    try:
        if not zerodha_auth.is_authenticated():
            raise HTTPException(status_code=401, detail="Not authenticated. Please login first.")
        
        trades_data = zerodha_trading.get_trades()
        logger.info("Successfully fetched trades")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Trades retrieved successfully",
            "data": trades_data
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch trades: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch trades: {str(e)}")

@router.get("/orders/{order_id}/trades")
async def get_order_trades(order_id: str):
    """
    Get trades for a specific order
    
    This endpoint returns the trades spawned and executed by a particular order
    """
    print("Getting order trades")
    try:
        if not zerodha_auth.is_authenticated():
            raise HTTPException(status_code=401, detail="Not authenticated. Please login first.")
        
        order_trades_data = zerodha_trading.get_order_trades(order_id)
        logger.info(f"Successfully fetched trades for order ID: {order_id}")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Order trades retrieved successfully",
            "data": order_trades_data
        })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch order trades: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch order trades: {str(e)}")

@router.get("/login-url")
async def get_login_url():
    """
    Get the login URL without redirecting
    
    This endpoint returns the login URL as JSON instead of redirecting
    """
    print("Getting login URL")
    try:
        # Check if credentials are configured first
        if not zerodha_auth.api_key or not zerodha_auth.api_secret:
            logger.error("Zerodha credentials not configured")
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "Zerodha credentials not configured. Please add ZERODHA_API_KEY and ZERODHA_API_SECRET to your .env file"
                }
            )
        
        login_url = zerodha_auth.get_login_url()
        logger.info("Generated login URL: " + login_url)
        
        # Automatically open the browser
        try:
            webbrowser.open(login_url)
            logger.info(f"Opened browser with login URL: {login_url}")
            return JSONResponse(content={
                "status": "success",
                "message": "Login URL generated and browser opened successfully",
                "data": {
                    "login_url": login_url,
                    "browser_opened": True
                }
            })
        except Exception as browser_error:
            logger.warning(f"Failed to open browser: {str(browser_error)}")
            return JSONResponse(content={
                "status": "success",
                "message": "Login URL generated successfully (browser could not be opened automatically)",
                "data": {
                    "login_url": login_url,
                    "browser_opened": False
                }
            })
        
    except ValueError as e:
        logger.error(f"Configuration error: {str(e)}")
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "message": str(e)
            }
        )
    except Exception as e:
        logger.error(f"Failed to generate login URL: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"Failed to generate login URL: {str(e)}"
            }
        ) 
