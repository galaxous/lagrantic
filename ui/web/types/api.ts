export interface ChainEntry {
  name: string
  tier: 'free' | 'local' | 'paid' | 'custom' | string
  runtime: string
  model: string
  available: boolean | null
  reason?: string
}

export interface HealthResponse {
  status: string
  service: string
  version: string
  node?: { name: string; roles: string[] }
  auth_required: boolean
  memory_enabled: boolean
  chain: ChainEntry[]
  memory?: { nodes: number; edges: number; sessions: number }
}

export interface ModelRow {
  name: string
  tier: string
  runtime: string
  model: string
  api_base?: string | null
  source: 'config' | 'runtime' | string
  enabled: boolean
  position: number | null
  price_in?: number | null
  price_out?: number | null
  timeout?: number | null
  max_concurrency?: number | null
  queue_wait?: number | null
  in_flight?: number
  overridden?: boolean
  available: boolean | null
  reason?: string | null
}

export interface UsageRow {
  name: string
  requests: number
  prompt_tokens: number
  completion_tokens: number
  cost_usd: number
}

export interface BudgetReport {
  day: string
  daily_usd: number
  spent_usd: number
  reserved_usd: number
  on_exceed: 'downgrade' | 'block' | string
  source: string
}

export interface MemoryStatRow {
  source: string
  queries: number
  hits: number
  hit_rate_pct: number
  avg_nodes: number
  total_est_tokens: number
}

export interface MemorySession {
  session_id: string
  nodes: number
  last_activity: number
}

export interface MemoryNode {
  id: string
  role: string
  content: string
  created_at: number
}

export interface SessionGraph {
  session_id: string
  nodes: MemoryNode[]
  edges: Array<{ src_id: string; dst_id: string; relation: string }>
}
