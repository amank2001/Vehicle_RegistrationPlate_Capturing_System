'use client';

import { useEffect } from 'react';
import { useWebSocket } from '@/hooks/useWebSocket';
import { Car, LogIn, LogOut, Clock } from 'lucide-react';

export default function RealtimeStats() {
  const { isConnected, latestStats, subscribe } = useWebSocket();

  useEffect(() => {
    if (isConnected) {
      subscribe(['stats']);
    }
  }, [isConnected, subscribe]);

  const stats = latestStats || {
    total_vehicles_today: 0,
    active_sessions: 0,
    total_entries_today: 0,
    total_exits_today: 0,
    average_duration_minutes: null,
  };

  const statCards = [
    {
      title: 'Vehicles Today',
      value: stats.total_vehicles_today,
      icon: Car,
      color: 'blue',
    },
    {
      title: 'Currently Inside',
      value: stats.active_sessions,
      icon: Car,
      color: 'green',
    },
    {
      title: 'Entries Today',
      value: stats.total_entries_today,
      icon: LogIn,
      color: 'indigo',
    },
    {
      title: 'Exits Today',
      value: stats.total_exits_today,
      icon: LogOut,
      color: 'purple',
    },
  ];

  const getColorClasses = (color: string) => {
    const colors: Record<string, string> = {
      blue: 'bg-blue-500',
      green: 'bg-green-500',
      indigo: 'bg-indigo-500',
      purple: 'bg-purple-500',
      orange: 'bg-orange-500',
    };
    return colors[color] || 'bg-gray-500';
  };

  return (
    <div className="space-y-4">
      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.title}
              className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6 transition-transform hover:scale-105"
            >
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                    {stat.title}
                  </p>
                  <p className="text-3xl font-bold text-gray-900 dark:text-white mt-2">
                    {stat.value}
                  </p>
                </div>
                <div className={`${getColorClasses(stat.color)} p-3 rounded-full`}>
                  <Icon className="w-6 h-6 text-white" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Average Duration Card */}
      {stats.average_duration_minutes !== null && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6">
          <div className="flex items-center gap-3">
            <div className="bg-orange-500 p-3 rounded-full">
              <Clock className="w-6 h-6 text-white" />
            </div>
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                Average Parking Duration
              </p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {stats.average_duration_minutes.toFixed(0)} minutes
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Connection Status */}
      {!isConnected && (
        <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-4">
          <p className="text-sm text-yellow-800 dark:text-yellow-200">
            ⚠️ Reconnecting to real-time updates...
          </p>
        </div>
      )}
    </div>
  );
}