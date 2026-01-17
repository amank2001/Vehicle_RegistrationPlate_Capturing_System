
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Types
export interface VehicleLog {
  id: number;
  license_plate: string;
  event_type: 'ENTRY' | 'EXIT';
  timestamp: string;
  confidence: number;
  image_path?: string;
  camera_id: string;
}

export interface VehicleSession {
  id: number;
  license_plate: string;
  entry_time: string;
  exit_time?: string;
  duration_minutes?: number;
  status: 'ACTIVE' | 'COMPLETED';
}

export interface DashboardStats {
  total_vehicles_today: number;
  active_sessions: number;
  total_entries_today: number;
  total_exits_today: number;
  average_duration_minutes: number | null;
}

export interface AlprStatus {
  is_running: boolean;
  processor_status: {
    frames_processed: number;
    stream_info: {
      url: string;
      fps: number;
      width: number;
      height: number;
      is_running: boolean;
      frame_count: number;
    };
    tracking_stats: {
      active_tracks: number;
    };
  } | null;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status?: number,
    public data?: any
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function fetchApi<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new ApiError(
        errorData.detail || `API Error: ${response.statusText}`,
        response.status,
        errorData
      );
    }

    return await response.json();
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    throw new ApiError(
      error instanceof Error ? error.message : 'Network error occurred'
    );
  }
}

export const api = {
  logs: {
    getAll: async (params?: {
      skip?: number;
      limit?: number;
      license_plate?: string;
      event_type?: 'ENTRY' | 'EXIT';
      start_date?: string;
      end_date?: string;
    }): Promise<VehicleLog[]> => {
      const queryParams = new URLSearchParams();
      if (params) {
        Object.entries(params).forEach(([key, value]) => {
          if (value !== undefined) {
            queryParams.append(key, String(value));
          }
        });
      }
      return fetchApi(`/api/logs/?${queryParams}`);
    },

    getRecent: async (limit: number = 20): Promise<VehicleLog[]> => {
      return fetchApi(`/api/logs/recent?limit=${limit}`);
    },

    getToday: async (): Promise<VehicleLog[]> => {
      return fetchApi('/api/logs/today');
    },

    create: async (log: {
      license_plate: string;
      event_type: 'ENTRY' | 'EXIT';
      confidence: number;
      image_path?: string;
      camera_id?: string;
    }): Promise<VehicleLog> => {
      return fetchApi('/api/logs/', {
        method: 'POST',
        body: JSON.stringify(log),
      });
    },
  },

  sessions: {
    getAll: async (params?: {
      skip?: number;
      limit?: number;
      status?: 'ACTIVE' | 'COMPLETED';
      license_plate?: string;
    }): Promise<VehicleSession[]> => {
      const queryParams = new URLSearchParams();
      if (params) {
        Object.entries(params).forEach(([key, value]) => {
          if (value !== undefined) {
            queryParams.append(key, String(value));
          }
        });
      }
      return fetchApi(`/api/sessions/?${queryParams}`);
    },

    getActive: async (): Promise<VehicleSession[]> => {
      return fetchApi('/api/sessions/active');
    },

    create: async (session: {
      license_plate: string;
      entry_time: string;
    }): Promise<VehicleSession> => {
      return fetchApi('/api/sessions/', {
        method: 'POST',
        body: JSON.stringify(session),
      });
    },

    update: async (
      id: number,
      data: {
        exit_time?: string;
        status?: 'COMPLETED';
      }
    ): Promise<VehicleSession> => {
      return fetchApi(`/api/sessions/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(data),
      });
    },
  },

  stats: {
    getDashboard: async (): Promise<DashboardStats> => {
      return fetchApi('/api/stats/dashboard');
    },

    getHourly: async (): Promise<Record<string, { entries: number; exits: number }>> => {
      return fetchApi('/api/stats/hourly');
    },
  },

  alpr: {
    start: async (): Promise<{ status: string; message: string }> => {
      return fetchApi('/api/alpr/start', { method: 'POST' });
    },

    stop: async (): Promise<{ status: string; message: string }> => {
      return fetchApi('/api/alpr/stop', { method: 'POST' });
    },

    restart: async (): Promise<{ status: string; message: string }> => {
      return fetchApi('/api/alpr/restart', { method: 'POST' });
    },

    getStatus: async (): Promise<{ status: string; data: AlprStatus }> => {
      return fetchApi('/api/alpr/status');
    },
  },

  websocket: {
    getClients: async (): Promise<{
      status: string;
      data: {
        count: number;
        clients: Array<{
          sid: string;
          connected_at: string;
          subscriptions: string[];
        }>;
      };
    }> => {
      return fetchApi('/api/ws/clients');
    },

    getStatus: async (): Promise<{
      status: string;
      is_active: boolean;
      connected_clients: number;
    }> => {
      return fetchApi('/api/ws/status');
    },
  },

  health: async (): Promise<{
    status: string;
    app: string;
    version: string;
    environment: string;
  }> => {
    return fetchApi('/health');
  },
};

export default api;