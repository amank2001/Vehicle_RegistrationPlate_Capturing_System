'use client';

import { useEffect, useState } from 'react';
import { useWebSocket } from '@/hooks/useWebSocket';
import { formatDistanceToNow } from 'date-fns';

interface Detection {
  license_plate: string;
  event_type: 'ENTRY' | 'EXIT';
  confidence: number;
  timestamp: string;
  image_url?: string;
  vehicle_type: string;
}

export default function LiveDetections() {
  const { isConnected, latestDetection, subscribe } = useWebSocket();
  const [detections, setDetections] = useState<Detection[]>([]);

  useEffect(() => {
    // Subscribe to detection events
    if (isConnected) {
      subscribe(['detections']);
    }
  }, [isConnected, subscribe]);

  useEffect(() => {
    // Add new detection to the list
    if (latestDetection) {
      setDetections(prev => [latestDetection, ...prev].slice(0, 10)); // Keep last 10
    }
  }, [latestDetection]);

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold text-gray-900 dark:text-white">
          Live Detections
        </h2>
        <div className="flex items-center">
          <div className={`w-3 h-3 rounded-full mr-2 ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
          <span className="text-sm text-gray-600 dark:text-gray-400">
            {isConnected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
      </div>

      <div className="space-y-3">
        {detections.length === 0 ? (
          <div className="text-center py-8 text-gray-500 dark:text-gray-400">
            <p>Waiting for vehicle detections...</p>
            <p className="text-sm mt-2">
              {isConnected ? 'Connected and listening' : 'Connecting to server...'}
            </p>
          </div>
        ) : (
          detections.map((detection, index) => (
            <div
              key={`${detection.license_plate}-${detection.timestamp}-${index}`}
              className={`p-4 rounded-lg border-2 transition-all duration-300 ${
                detection.event_type === 'ENTRY'
                  ? 'border-green-500 bg-green-50 dark:bg-green-900/20'
                  : 'border-red-500 bg-red-50 dark:bg-red-900/20'
              } ${index === 0 ? 'ring-2 ring-blue-500' : ''}`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <span className="text-2xl font-bold text-gray-900 dark:text-white">
                      {detection.license_plate}
                    </span>
                    <span
                      className={`px-2 py-1 text-xs font-semibold rounded-full ${
                        detection.event_type === 'ENTRY'
                          ? 'bg-green-500 text-white'
                          : 'bg-red-500 text-white'
                      }`}
                    >
                      {detection.event_type}
                    </span>
                  </div>
                  
                  <div className="mt-2 flex items-center gap-4 text-sm text-gray-600 dark:text-gray-400">
                    <span>
                      {formatDistanceToNow(new Date(detection.timestamp), { addSuffix: true })}
                    </span>
                    <span>•</span>
                    <span>Confidence: {(detection.confidence * 100).toFixed(1)}%</span>
                    <span>•</span>
                    <span className="capitalize">{detection.vehicle_type}</span>
                  </div>
                </div>

                {detection.image_url && (
                  <div className="ml-4">
                    <img
                      src={detection.image_url}
                      alt={detection.license_plate}
                      className="w-20 h-20 object-cover rounded-lg"
                    />
                  </div>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}