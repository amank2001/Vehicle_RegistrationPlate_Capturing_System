'use client';

import { useEffect, useState } from 'react';
import { Video, VideoOff, Play, Square } from 'lucide-react';

export default function LiveViewPage() {
  const [alprStatus, setAlprStatus] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    checkAlprStatus();
    const interval = setInterval(checkAlprStatus, 3000);
    return () => clearInterval(interval);
  }, []);

  const checkAlprStatus = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/alpr/status');
      const data = await response.json();
      setAlprStatus(data.data);
    } catch (error) {
      console.error('Error checking ALPR status:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const startAlpr = async () => {
    try {
      await fetch('http://localhost:8000/api/alpr/start', { method: 'POST' });
      setTimeout(checkAlprStatus, 1000);
    } catch (error) {
      console.error('Error starting ALPR:', error);
    }
  };

  const stopAlpr = async () => {
    try {
      await fetch('http://localhost:8000/api/alpr/stop', { method: 'POST' });
      setTimeout(checkAlprStatus, 1000);
    } catch (error) {
      console.error('Error stopping ALPR:', error);
    }
  };

  const isRunning = alprStatus?.is_running || false;

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
          Live Camera View
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          Real-time video feed from CCTV camera with ALPR processing
        </p>
      </div>

      {/* ALPR Control */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6 mb-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className={`w-4 h-4 rounded-full ${isRunning ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
            <div>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                ALPR Service Status
              </h3>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                {isRunning ? 'Processing video stream' : 'Service stopped'}
              </p>
            </div>
          </div>

          <div className="flex gap-3">
            {!isRunning ? (
              <button
                onClick={startAlpr}
                className="flex items-center gap-2 px-6 py-3 bg-green-500 text-white rounded-lg
                         hover:bg-green-600 transition-colors font-medium"
              >
                <Play className="w-5 h-5" />
                Start ALPR
              </button>
            ) : (
              <button
                onClick={stopAlpr}
                className="flex items-center gap-2 px-6 py-3 bg-red-500 text-white rounded-lg
                         hover:bg-red-600 transition-colors font-medium"
              >
                <Square className="w-5 h-5" />
                Stop ALPR
              </button>
            )}
          </div>
        </div>

        {/* Processing Stats */}
        {isRunning && alprStatus?.processor_status && (
          <div className="mt-6 grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-gray-50 dark:bg-gray-700 rounded-lg p-4">
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Frames Processed</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {alprStatus.processor_status.frames_processed || 0}
              </p>
            </div>
            <div className="bg-gray-50 dark:bg-gray-700 rounded-lg p-4">
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Active Tracks</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {alprStatus.processor_status.tracking_stats?.active_tracks || 0}
              </p>
            </div>
            <div className="bg-gray-50 dark:bg-gray-700 rounded-lg p-4">
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Stream FPS</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {alprStatus.processor_status.stream_info?.fps || 0}
              </p>
            </div>
            <div className="bg-gray-50 dark:bg-gray-700 rounded-lg p-4">
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-1">Resolution</p>
              <p className="text-lg font-bold text-gray-900 dark:text-white">
                {alprStatus.processor_status.stream_info?.width || 0} x {alprStatus.processor_status.stream_info?.height || 0}
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Video Feed */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg overflow-hidden">
        <div className="aspect-video bg-gray-900 flex items-center justify-center">
          {isRunning ? (
            <div className="text-center">
              <Video className="w-16 h-16 text-gray-600 mx-auto mb-4" />
              <p className="text-gray-400 text-lg mb-2">Live video streaming</p>
              <p className="text-gray-500 text-sm">
                Video feed visualization coming soon
              </p>
              <p className="text-gray-600 text-xs mt-2">
                (Phase 3 - Frame streaming via WebSocket will be implemented next)
              </p>
            </div>
          ) : (
            <div className="text-center">
              <VideoOff className="w-16 h-16 text-gray-600 mx-auto mb-4" />
              <p className="text-gray-400 text-lg mb-2">Camera feed stopped</p>
              <p className="text-gray-500 text-sm">Start ALPR service to view live feed</p>
            </div>
          )}
        </div>
      </div>

      {/* Camera Info */}
      {isRunning && alprStatus?.processor_status?.stream_info && (
        <div className="mt-6 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
          <h4 className="text-sm font-semibold text-blue-900 dark:text-blue-200 mb-2">
            Camera Information
          </h4>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4 text-sm">
            <div>
              <span className="text-blue-700 dark:text-blue-400">URL:</span>
              <p className="text-blue-900 dark:text-blue-200 font-mono text-xs break-all">
                {alprStatus.processor_status.stream_info.url}
              </p>
            </div>
            <div>
              <span className="text-blue-700 dark:text-blue-400">Status:</span>
              <p className="text-blue-900 dark:text-blue-200">
                {alprStatus.processor_status.stream_info.is_running ? 'Connected' : 'Disconnected'}
              </p>
            </div>
            <div>
              <span className="text-blue-700 dark:text-blue-400">Frame Count:</span>
              <p className="text-blue-900 dark:text-blue-200">
                {alprStatus.processor_status.stream_info.frame_count || 0}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}