import { useEffect, useRef, useState, useCallback } from 'react';
import io, { Socket } from 'socket.io-client';

interface DetectionEvent {
  license_plate: string;
  event_type: 'ENTRY' | 'EXIT';
  confidence: number;
  timestamp: string;
  image_url?: string;
  camera_id: string;
  vehicle_type: string;
}

interface StatsUpdate {
  total_vehicles_today: number;
  active_sessions: number;
  total_entries_today: number;
  total_exits_today: number;
  average_duration_minutes: number | null;
  timestamp: string;
}

interface WebSocketHookReturn {
  isConnected: boolean;
  latestDetection: DetectionEvent | null;
  latestStats: StatsUpdate | null;
  error: string | null;
  subscribe: (events: string[]) => void;
  unsubscribe: (events: string[]) => void;
}

export const useWebSocket = (): WebSocketHookReturn => {
  const socketRef = useRef<Socket | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [latestDetection, setLatestDetection] = useState<DetectionEvent | null>(null);
  const [latestStats, setLatestStats] = useState<StatsUpdate | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Get WebSocket URL from environment or default to backend URL
    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || 'http://localhost:8000';
    const wsPath = process.env.NEXT_PUBLIC_WS_PATH || '/ws/socket.io';

    // Create socket connection
    const socket = io(wsUrl, {
      path: wsPath,
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionAttempts: 5,
      reconnectionDelay: 1000,
    });

    socketRef.current = socket;

    // Connection handlers
    socket.on('connect', () => {
      console.log('WebSocket connected');
      setIsConnected(true);
      setError(null);
    });

    socket.on('disconnect', () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
    });

    socket.on('connect_error', (err) => {
      console.error('WebSocket connection error:', err);
      setError(err.message);
      setIsConnected(false);
    });

    // Event handlers
    socket.on('connected', (data) => {
      console.log('Connection acknowledged:', data);
    });

    socket.on('detections', (event) => {
      console.log('Detection received:', event);
      if (event.data) {
        setLatestDetection(event.data);
      }
    });

    socket.on('stats', (event) => {
      console.log('Stats update received:', event);
      if (event.data) {
        setLatestStats(event.data);
      }
    });

    // Cleanup on unmount
    return () => {
      if (socket.connected) {
        socket.disconnect();
      }
    };
  }, []);

  const subscribe = useCallback((events: string[]) => {
    if (socketRef.current && isConnected) {
      socketRef.current.emit('subscribe', { events });
      console.log('Subscribed to events:', events);
    }
  }, [isConnected]);

  const unsubscribe = useCallback((events: string[]) => {
    if (socketRef.current && isConnected) {
      socketRef.current.emit('unsubscribe', { events });
      console.log('Unsubscribed from events:', events);
    }
  }, [isConnected]);

  return {
    isConnected,
    latestDetection,
    latestStats,
    error,
    subscribe,
    unsubscribe,
  };
};