// API Response Types
export interface ServiceHeartbeat {
  id: number;
  service_name: string;
  status: 'HEALTHY' | 'DEGRADED' | 'DOWN';
  last_seen: string;
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface CacheStatistic {
  id: number;
  timestamp: string;
  hits: number;
  misses: number;
  evictions: number;
  keys_count: number;
  memory_used_mb: number;
  hit_rate: number;
}

export interface DashboardSummary {
  system_health: {
    status: 'HEALTHY' | 'DEGRADED' | 'DOWN';
    healthy_services: number;
    total_services: number;
    degraded_services: string[];
    down_services: string[];
  };
  cache_performance: {
    current_hit_rate: number;
    total_hits: number;
    total_misses: number;
    memory_used_mb: number;
    keys_count: number;
  };
  worker_stats: {
    total_processed: number;
    total_failed: number;
    success_rate: number;
  };
}

export interface Admin {
  id: number;
  email: string;
  name: string;
  role: 'OWNER' | 'OPS' | 'FINANCE' | 'SUPPORT';
  is_active: boolean;
  created_at: string;
  last_login_at?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  admin: Admin;
}
