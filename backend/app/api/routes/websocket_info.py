from fastapi import APIRouter
from app.services.websocket.manager import get_ws_manager

router = APIRouter()


@router.get("/clients")
def get_connected_clients():
    """
    Get list of connected WebSocket clients
    
    Returns information about all active WebSocket connections
    """
    ws_manager = get_ws_manager()
    
    if not ws_manager:
        return {
            "status": "error",
            "message": "WebSocket manager not initialized"
        }
    
    return {
        "status": "success",
        "data": {
            "count": ws_manager.get_connected_clients_count(),
            "clients": ws_manager.get_clients_info()
        }
    }


@router.get("/status")
def get_websocket_status():
    """
    Get WebSocket server status
    """
    ws_manager = get_ws_manager()
    
    if not ws_manager:
        return {
            "status": "error",
            "message": "WebSocket manager not initialized",
            "is_active": False
        }
    
    return {
        "status": "success",
        "is_active": True,
        "connected_clients": ws_manager.get_connected_clients_count()
    }