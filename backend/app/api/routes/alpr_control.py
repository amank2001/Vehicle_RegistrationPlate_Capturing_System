from fastapi import APIRouter, HTTPException
from app.services.alpr.service_manager import alpr_service_manager

router = APIRouter()


@router.post("/start")
async def start_alpr_service():
    """
    Start ALPR processing service
    
    This will begin processing the video stream and detecting vehicles
    """
    try:
        await alpr_service_manager.start()
        return {
            "status": "success",
            "message": "ALPR service started"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start service: {str(e)}")


@router.post("/stop")
async def stop_alpr_service():
    """
    Stop ALPR processing service
    """
    try:
        await alpr_service_manager.stop()
        return {
            "status": "success",
            "message": "ALPR service stopped"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop service: {str(e)}")


@router.get("/status")
def get_alpr_status():
    """
    Get current ALPR service status
    
    Returns processor information, frame count, and tracking statistics
    """
    try:
        status = alpr_service_manager.get_status()
        return {
            "status": "success",
            "data": status
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")


@router.post("/restart")
async def restart_alpr_service():
    """
    Restart ALPR processing service
    """
    try:
        await alpr_service_manager.stop()
        await alpr_service_manager.start()
        return {
            "status": "success",
            "message": "ALPR service restarted"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to restart service: {str(e)}")