// API Types for AI Middleware

export type Provider = 'openai' | 'anthropic' | 'local' | string;

export interface Model {
  id: string;
  name: string;
  provider: Provider;
  context_length?: number;
  supports_streaming?: boolean;
}

export interface Message {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

export interface ChatRequest {
  provider: Provider;
  model: string;
  messages: Message[];
  temperature?: number;
  max_tokens?: number;
  stream?: boolean;
}

export interface ChatResponse {
  id: string;
  model: string;
  choices: Array<{
    message: Message;
    finish_reason: string;
  }>;
  usage?: {
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  };
}

export interface CompletionRequest {
  provider: Provider;
  model: string;
  prompt: string;
  suffix?: string;
  temperature?: number;
  max_tokens?: number;
  stream?: boolean;
}

export interface CompletionResponse {
  id: string;
  model: string;
  choices: Array<{
    text: string;
    finish_reason: string;
  }>;
  usage?: {
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  };
}

export interface EmbeddingsRequest {
  provider: Provider;
  model: string;
  input: string | string[];
}

export interface EmbeddingsResponse {
  model: string;
  data: Array<{
    object: string;
    embedding: number[];
    index: number;
  }>;
  usage: {
    prompt_tokens: number;
    total_tokens: number;
  };
}

export interface HealthResponse {
  status?: string;
  version?: string;
  providers: Record<Provider, Model[]>;
}

export interface UsageStats {
  total_requests?: number;
  total_tokens?: number;
  prompt_tokens?: number;
  completion_tokens?: number;
  by_provider: Record<string, {
    requests: number;
    tokens: number;
  }>;
  by_api_key?: Record<string, {
    requests: number;
    tokens: number;
  }>;
}

export interface WorkflowNode {
  id: string;
  type: string;
  name: string;
  config: Record<string, unknown>;
}

export interface Workflow {
  name: string;
  description?: string;
  nodes: WorkflowNode[];
  edges: Array<{
    source: string;
    target: string;
  }>;
  created_at?: string;
  updated_at?: string;
}

export interface WorkflowExecuteRequest {
  workflow: Workflow;
  input: Record<string, unknown>;
}

export interface WorkflowExecuteResponse {
  workflow_name: string;
  output: Record<string, unknown>;
  execution_time: number;
  nodes_executed: number;
}

export interface WorkflowListResponse {
  workflows: Array<{
    name: string;
    description?: string;
    node_count: number;
    created_at: string;
    updated_at: string;
  }>;
}