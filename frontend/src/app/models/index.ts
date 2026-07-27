export type UserRole = 'ADMIN' | 'EMPLOYEE' | 'CUSTOMER' | 'AUDITOR';

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  role: UserRole;
  expires_in: number;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole | string;
  is_active: boolean;
  customer_id?: string | null;
  created_at: string;
}

export interface SourceCitation {
  document: string;
  page: number;
  score?: number;
}

export interface ChatResponse {
  answer: string;
  sources: SourceCitation[];
  conversation_id?: number | null;
  tokens_used: number;
  latency_ms: number;
  retrieval_score?: number | null;
  tool_used?: string | null;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: SourceCitation[];
  toolUsed?: string | null;
}

export interface DocumentItem {
  id: number;
  name: string;
  document_type: string;
  current_version: string;
  status: string;
  created_at: string;
  updated_at: string;
  page_count?: number;
}

export interface MonitoringSummary {
  request_count: number;
  error_count: number;
  average_latency_ms: number;
  total_tokens: number;
  total_cost_usd: number;
  policy_searches: number;
  embedding_time_ms: number;
  retrieval_time_ms: number;
  llm_generation_time_ms: number;
  monthly_cost_usd: number;
}

export interface AuditLog {
  id: number;
  user_id?: number | null;
  event_type: string;
  event_category: string;
  details: string;
  ip_address?: string | null;
  success: boolean;
  created_at: string;
}
