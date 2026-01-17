import socketio
from typing import Dict, Any, List, Optional
from datetime import datetime
from loguru import logger
from app.core.config import settings


class WebSocketManager:
    """
    Manages WebSocket connections and event broadcasting
    Handles real-time communication with frontend clients
    """
    
    def __init__(self, sio: socketio.AsyncServer):
        """
        Initialize WebSocket manager
        
        Args:
            sio: Socket.IO server instance
        """
        self.sio = sio
        self.connected_clients: Dict[str, Dict[str, Any]] = {}
        
        self._register_handlers()
        
        logger.info("WebSocket Manager initialized")
    
    def _register_handlers(self):
        """Register Socket.IO event handlers"""
        
        @self.sio.event
        async def connect(sid, environ):
            """Handle client connection"""
            self.connected_clients[sid] = {
                'connected_at': datetime.now(),
                'subscriptions': []
            }
            logger.info(f"Client connected: {sid} - Total clients: {len(self.connected_clients)}")
            
            await self.sio.emit('connected', {
                'status': 'success',
                'message': 'Connected to ALPR system',
                'timestamp': datetime.now().isoformat()
            }, room=sid)
        
        @self.sio.event
        async def disconnect(sid):
            """Handle client disconnection"""
            if sid in self.connected_clients:
                del self.connected_clients[sid]
            logger.info(f"Client disconnected: {sid} - Total clients: {len(self.connected_clients)}")
        
        @self.sio.event
        async def subscribe(sid, data):
            """
            Handle subscription to specific events
            
            Args:
                data: {'events': ['detections', 'stats', 'live_feed']}
            """
            if sid in self.connected_clients:
                events = data.get('events', [])
                self.connected_clients[sid]['subscriptions'] = events
                logger.info(f"Client {sid} subscribed to: {events}")
                
                await self.sio.emit('subscribed', {
                    'status': 'success',
                    'subscriptions': events
                }, room=sid)
        
        @self.sio.event
        async def unsubscribe(sid, data):
            """Handle unsubscription from events"""
            if sid in self.connected_clients:
                events = data.get('events', [])
                current = self.connected_clients[sid]['subscriptions']
                self.connected_clients[sid]['subscriptions'] = [
                    e for e in current if e not in events
                ]
                logger.info(f"Client {sid} unsubscribed from: {events}")
        
        @self.sio.event
        async def ping(sid):
            """Handle ping from client"""
            await self.sio.emit('pong', {'timestamp': datetime.now().isoformat()}, room=sid)
    
    async def emit_detection(self, detection_data: Dict[str, Any]):
        """
        Broadcast vehicle detection event to all connected clients
        
        Args:
            detection_data: Detection information
        """
        event_data = {
            'type': 'vehicle_detection',
            'data': {
                'license_plate': detection_data.get('license_plate'),
                'event_type': detection_data.get('event_type'),
                'confidence': detection_data.get('confidence'),
                'timestamp': detection_data.get('timestamp').isoformat() if detection_data.get('timestamp') else None,
                'image_url': f"/api/{detection_data.get('image_path')}" if detection_data.get('image_path') else None,
                'camera_id': detection_data.get('camera_id'),
                'vehicle_type': detection_data.get('vehicle_type', 'unknown')
            },
            'timestamp': datetime.now().isoformat()
        }
        
        await self._broadcast_to_subscribers('detections', event_data)
        
        logger.debug(f"Broadcasted detection: {detection_data.get('license_plate')} - {detection_data.get('event_type')}")
    
    async def emit_stats_update(self, stats_data: Dict[str, Any]):
        """
        Broadcast statistics update
        
        Args:
            stats_data: Statistics data
        """
        event_data = {
            'type': 'stats_update',
            'data': stats_data,
            'timestamp': datetime.now().isoformat()
        }
        
        await self._broadcast_to_subscribers('stats', event_data)
        logger.debug("Broadcasted stats update")
    
    async def emit_session_update(self, session_data: Dict[str, Any]):
        """
        Broadcast session update (entry/exit events)
        
        Args:
            session_data: Session information
        """
        event_data = {
            'type': 'session_update',
            'data': session_data,
            'timestamp': datetime.now().isoformat()
        }
        
        await self._broadcast_to_subscribers('sessions', event_data)
        logger.debug("Broadcasted session update")
    
    async def emit_system_status(self, status_data: Dict[str, Any]):
        """
        Broadcast system status update
        
        Args:
            status_data: System status information
        """
        event_data = {
            'type': 'system_status',
            'data': status_data,
            'timestamp': datetime.now().isoformat()
        }
        
        await self.sio.emit('system_status', event_data)
        logger.debug("Broadcasted system status")
    
    async def emit_live_frame(self, frame_data: str, metadata: Optional[Dict] = None):
        """
        Broadcast live video frame (base64 encoded)
        
        Args:
            frame_data: Base64 encoded frame
            metadata: Additional frame metadata
        """
        event_data = {
            'type': 'live_frame',
            'data': {
                'frame': frame_data,
                'metadata': metadata or {}
            },
            'timestamp': datetime.now().isoformat()
        }
        
        await self._broadcast_to_subscribers('live_feed', event_data)
    
    async def _broadcast_to_subscribers(self, event_type: str, data: Dict[str, Any]):
        """
        Broadcast event to clients subscribed to specific event type
        
        Args:
            event_type: Type of event (detections, stats, sessions, live_feed)
            data: Event data
        """
        for sid, client_info in self.connected_clients.items():
            if event_type in client_info['subscriptions'] or not client_info['subscriptions']:
                await self.sio.emit(event_type, data, room=sid)
    
    async def broadcast_to_all(self, event_name: str, data: Dict[str, Any]):
        """
        Broadcast event to all connected clients
        
        Args:
            event_name: Event name
            data: Event data
        """
        await self.sio.emit(event_name, data)
        logger.debug(f"Broadcasted {event_name} to all clients")
    
    def get_connected_clients_count(self) -> int:
        """Get number of connected clients"""
        return len(self.connected_clients)
    
    def get_clients_info(self) -> List[Dict[str, Any]]:
        """
        Get information about connected clients
        
        Returns:
            List[Dict]: Client information
        """
        return [
            {
                'sid': sid,
                'connected_at': info['connected_at'].isoformat(),
                'subscriptions': info['subscriptions']
            }
            for sid, info in self.connected_clients.items()
        ]


# Global WebSocket manager instance (will be initialized in main.py)
ws_manager: Optional[WebSocketManager] = None


def get_ws_manager() -> Optional[WebSocketManager]:
    """Get WebSocket manager instance"""
    return ws_manager


def init_ws_manager(sio: socketio.AsyncServer) -> WebSocketManager:
    """
    Initialize WebSocket manager
    
    Args:
        sio: Socket.IO server instance
    
    Returns:
        WebSocketManager: Initialized manager
    """
    global ws_manager
    ws_manager = WebSocketManager(sio)
    return ws_manager