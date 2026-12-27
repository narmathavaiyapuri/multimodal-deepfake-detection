export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  is_admin: boolean;
  organization?: string | null;
  avatar_url?: string | null;
  created_at: string;
  last_login?: string | null;
}

export interface Evidence {
  id?: number;
  title?: string | null;
  url?: string | null;
  source?: string | null;
  snippet?: string | null;
  similarity_score?: number | null;
  stance?: string | null;
}

export interface Analysis {
  id: number;
  user_id: number;
  analysis_type: 'image' | 'video' | 'text' | 'audio' | 'fact_check';
  status: 'pending' | 'processing' | 'completed' | 'failed';
  result?: string | null;
  confidence?: number | null;
  input_text?: string | null;
  file_name?: string | null;
  file_size?: number | null;
  file_type?: string | null;
  model_used?: string | null;
  processing_time?: number | null;
  extra_data?: Record<string, any> | null;
  error_message?: string | null;
  created_at: string;
  evidence: Evidence[];
}

export interface AnalysisListResponse {
  items: Analysis[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface DashboardStats {
  total_analyses: number;
  deepfake_detections: number;
  ai_text_detections: number;
  supported_claims: number;
  contradicted_claims: number;
  unverified_claims: number;
  real_detections: number;
  type_breakdown: Record<string, number>;
  result_breakdown: Record<string, number>;
  recent_analyses: Analysis[];
}

export interface ReportRecord {
  id: number;
  analysis_id: number;
  file_name: string;
  created_at: string;
}

export interface ModelStatusEntry {
  loaded: boolean;
  error: string | null;
  model_id: string;
  description: string;
}
