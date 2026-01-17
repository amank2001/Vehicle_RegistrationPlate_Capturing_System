'use client';

import { useEffect, useState } from 'react';
import { Clock, Download } from 'lucide-react';
import { format, formatDistanceToNow } from 'date-fns';

interface VehicleSession {
  id: number;
  license_plate: string;
  entry_time: string;
  exit_time?: string;
  duration_minutes?: number;
  status: 'ACTIVE' | 'COMPLETED';
}

export default function SessionsPage() {
  const [activeSessions, setActiveSessions] = useState<VehicleSession[]>([]);
  const [completedSessions, setCompletedSessions] = useState<VehicleSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'active' | 'completed'>('active');

  useEffect(() => {
    fetchSessions();
    // Refresh every 10 seconds
    const interval = setInterval(fetchSessions, 10000);
    return () => clearInterval(interval);
  }, []);

  const fetchSessions = async () => {
    try {
      setLoading(true);
      
      // Fetch active sessions
      const activeRes = await fetch('http://localhost:8000/api/sessions/active');
      const activeData = await activeRes.json();
      setActiveSessions(activeData);

      // Fetch completed sessions
      const completedRes = await fetch('http://localhost:8000/api/sessions/?status=COMPLETED&limit=50');
      const completedData = await completedRes.json();
      setCompletedSessions(completedData);
    } catch (error) {
      console.error('Error fetching sessions:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatDuration = (minutes?: number) => {
    if (!minutes) return '-';
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    return hours > 0 ? `${hours}h ${mins}m` : `${mins}m`;
  };

  const exportToCSV = () => {
    const sessions = activeTab === 'active' ? activeSessions : completedSessions;
    const headers = ['ID', 'License Plate', 'Entry Time', 'Exit Time', 'Duration (min)', 'Status'];
    const rows = sessions.map(session => [
      session.id,
      session.license_plate,
      session.entry_time,
      session.exit_time || '-',
      session.duration_minutes || '-',
      session.status
    ]);

    const csv = [
      headers.join(','),
      ...rows.map(row => row.join(','))
    ].join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sessions-${activeTab}-${format(new Date(), 'yyyy-MM-dd')}.csv`;
    a.click();
  };

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
          Parking Sessions
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          Track active and completed parking sessions
        </p>
      </div>

      {/* Tabs */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg mb-6">
        <div className="border-b border-gray-200 dark:border-gray-700">
          <div className="flex">
            <button
              onClick={() => setActiveTab('active')}
              className={`px-6 py-4 font-medium transition-colors ${
                activeTab === 'active'
                  ? 'border-b-2 border-blue-500 text-blue-600 dark:text-blue-400'
                  : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
              }`}
            >
              Active Sessions ({activeSessions.length})
            </button>
            <button
              onClick={() => setActiveTab('completed')}
              className={`px-6 py-4 font-medium transition-colors ${
                activeTab === 'completed'
                  ? 'border-b-2 border-blue-500 text-blue-600 dark:text-blue-400'
                  : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
              }`}
            >
              Completed Sessions ({completedSessions.length})
            </button>
          </div>
        </div>

        {/* Actions */}
        <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700 flex justify-between items-center">
          <div className="text-sm text-gray-600 dark:text-gray-400">
            {activeTab === 'active' ? 'Vehicles currently inside' : 'Recently completed sessions'}
          </div>
          <div className="flex gap-3">
            <button
              onClick={exportToCSV}
              className="flex items-center gap-2 px-4 py-2 bg-blue-500 text-white rounded-lg
                       hover:bg-blue-600 transition-colors"
            >
              <Download className="w-4 h-4" />
              Export CSV
            </button>
            <button
              onClick={fetchSessions}
              className="px-4 py-2 bg-gray-500 text-white rounded-lg
                       hover:bg-gray-600 transition-colors"
            >
              Refresh
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="p-6">
          {loading ? (
            <div className="text-center py-8 text-gray-500 dark:text-gray-400">
              Loading sessions...
            </div>
          ) : activeTab === 'active' ? (
            // Active Sessions
            activeSessions.length === 0 ? (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                No active sessions
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {activeSessions.map((session) => (
                  <div
                    key={session.id}
                    className="border-2 border-green-500 bg-green-50 dark:bg-green-900/20 rounded-lg p-4"
                  >
                    <div className="flex items-start justify-between mb-3">
                      <span className="text-2xl font-bold text-gray-900 dark:text-white">
                        {session.license_plate}
                      </span>
                      <span className="px-2 py-1 text-xs font-semibold bg-green-500 text-white rounded-full">
                        ACTIVE
                      </span>
                    </div>
                    <div className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
                      <div className="flex items-center gap-2">
                        <Clock className="w-4 h-4" />
                        <span>Entered: {formatDistanceToNow(new Date(session.entry_time), { addSuffix: true })}</span>
                      </div>
                      <div className="text-xs text-gray-500 dark:text-gray-500">
                        {format(new Date(session.entry_time), 'MMM dd, yyyy HH:mm')}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )
          ) : (
            // Completed Sessions
            completedSessions.length === 0 ? (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                No completed sessions
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gray-50 dark:bg-gray-700 border-b border-gray-200 dark:border-gray-600">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
                        License Plate
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
                        Entry Time
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
                        Exit Time
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
                        Duration
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                    {completedSessions.map((session) => (
                      <tr key={session.id} className="hover:bg-gray-50 dark:hover:bg-gray-700/50">
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className="text-lg font-bold text-gray-900 dark:text-white">
                            {session.license_plate}
                          </span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 dark:text-gray-400">
                          {format(new Date(session.entry_time), 'MMM dd, HH:mm')}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 dark:text-gray-400">
                          {session.exit_time ? format(new Date(session.exit_time), 'MMM dd, HH:mm') : '-'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className="px-3 py-1 bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400 rounded-full text-sm font-medium">
                            {formatDuration(session.duration_minutes)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          )}
        </div>
      </div>
    </div>
  );
}