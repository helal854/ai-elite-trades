// API Response Types

export interface Trader {
  id: number;
  trader_id: string;
  nickname?: string;
  rank?: number;
  roi?: number;
  win_rate?: number;
  pnl?: number;
  trade_count?: number;
  status: 'ACTIVE' | 'INACTIVE' | 'MONITORING';
  created_at: string;
  updated_at: string;
}

export interface Signal {
  id: number;
  trader_id: string;
  symbol: string;
  signal_type: 'OPEN' | 'SCALE_IN' | 'CLOSE';
  side: 'LONG' | 'SHORT';
  entry_price?: number;
  quantity?: number;
  leverage?: number;
  risk_percentage?: number;
  status: 'PENDING' | 'APPROVED' | 'REJECTED' | 'SENT';
  ai_decision_id?: number;
  confidence_score?: number;
  created_at: string;
  updated_at: string;
}

export interface AIDecision {
  id: number;
  signal_id: number;
  ta_passed: boolean;
  ta_result?: any;
  gpt_decision: 'APPROVE' | 'REJECT';
  gpt_reasoning?: string;
  confidence_score: number;
  created_at: string;
}

export interface OutboxEvent {
  id: number;
  event_type: string;
  payload: any;
  status: 'PENDING' | 'CLAIMED' | 'SENT' | 'FAILED' | 'DEAD_LETTER';
  retry_count: number;
  max_retries: number;
  next_retry_at?: string;
  claimed_at?: string;
  sent_at?: string;
  error_message?: string;
  created_at: string;
  updated_at: string;
}

export interface MessageTemplate {
  id: number;
  name: string;
  description?: string;
  template_type: 'SIGNAL_OPEN' | 'SIGNAL_SCALE_IN' | 'SIGNAL_CLOSE' | 'SUBSCRIPTION_WELCOME' | 'CUSTOM';
  content: string;
  variables?: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TelegramMessage {
  id: number;
  chat_id: string;
  message_id: string;
  thread_id?: string;
  content: string;
  status: 'SENT' | 'FAILED';
  error_message?: string;
  sent_at: string;
}

export interface SystemSetting {
  key: string;
  value: string;
  description?: string;
  updated_at: string;
}

export interface ServiceHeartbeat {
  service_name: string;
  status: 'HEALTHY' | 'DEGRADED' | 'DOWN';
  last_heartbeat: string;
  metadata?: any;
}

export interface CacheStatistics {
  cache_type: string;
  hit_count: number;
  miss_count: number;
  hit_rate: number;
  total_keys: number;
  memory_usage_mb?: number;
  timestamp: string;
}

export interface AuditLog {
  id: number;
  admin_id: number;
  admin_username: string;
  action: string;
  resource_type: string;
  resource_id?: string;
  details?: any;
  ip_address?: string;
  created_at: string;
}

export interface Admin {
  id: number;
  username: string;
  email: string;
  role: 'OWNER' | 'OPS' | 'FINANCE' | 'SUPPORT';
  is_active: boolean;
  last_login?: string;
  created_at: string;
}

export interface User {
  id: number;
  telegram_user_id: string;
  username?: string;
  first_name?: string;
  last_name?: string;
  status: 'ACTIVE' | 'SUSPENDED' | 'BANNED';
  created_at: string;
}

export interface Subscription {
  id: number;
  user_id: number;
  plan_id: number;
  status: 'ACTIVE' | 'EXPIRED' | 'CANCELLED';
  start_date: string;
  end_date: string;
  auto_renew: boolean;
  created_at: string;
}

export interface Payment {
  id: number;
  user_id: number;
  order_id: number;
  payment_id: string;
  amount: number;
  currency: string;
  status: 'PENDING' | 'CONFIRMED' | 'FAILED' | 'REFUNDED';
  payment_method?: string;
  created_at: string;
  updated_at: string;
}

export interface ExternalAPI {
  id: number;
  name: string;
  api_type: string;
  base_url: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Plugin {
  id: number;
  name: string;
  plugin_type: string;
  is_active: boolean;
  config?: any;
  created_at: string;
  updated_at: string;
}

// Dashboard Statistics
export interface DashboardStats {
  total_traders: number;
  active_traders: number;
  total_signals_today: number;
  approved_signals_today: number;
  total_users: number;
  active_subscriptions: number;
}

// Login/Auth
export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  admin: Admin;
}

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  role: string;
}
