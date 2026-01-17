import RealtimeStats from '@/components/RealtimeStats';
import LiveDetections from '@/components/LiveDetections';

export default function DashboardPage() {
  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
          Dashboard
        </h1>
        <p className="text-gray-600 dark:text-gray-400">
          Real-time vehicle tracking and license plate recognition
        </p>
      </div>

      {/* Real-time Stats */}
      <div className="mb-8">
        <RealtimeStats />
      </div>

      {/* Live Detections */}
      <LiveDetections />
    </div>
  );
}