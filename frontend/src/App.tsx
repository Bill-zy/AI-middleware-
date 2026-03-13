import { useState, useEffect, useCallback } from 'react';
import { ChatPanel } from './components/chat/ChatPanel';
import { CompletionPanel } from './components/completion/CompletionPanel';
import { EmbeddingsPanel } from './components/embeddings/EmbeddingsPanel';
import { WorkflowPanel } from './components/workflow/WorkflowPanel';
import { StatsPanel } from './components/stats/StatsPanel';
import { Button } from './components/ui';
import { api, type Provider, type Model } from './lib/api';
import type { UsageStats } from './types/api';

type Tab = 'chat' | 'complete' | 'embeddings' | 'workflow' | 'stats';

interface WorkflowListItem {
  name: string;
  description?: string;
  node_count: number;
  created_at: string;
  updated_at: string;
}

function App() {
  const [activeTab, setActiveTab] = useState<Tab>('chat');
  const [providers, setProviders] = useState<Record<Provider, Model[]>>({});
  const [stats, setStats] = useState<UsageStats | null>(null);
  const [workflows, setWorkflows] = useState<WorkflowListItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadProviders = useCallback(async () => {
    try {
      const health = await api.health();
      setProviders(health.providers || {});
    } catch (err) {
      console.error('Failed to load providers:', err);
    }
  }, []);

  const loadStats = useCallback(async () => {
    try {
      const usageStats = await api.getUsageStats();
      setStats(usageStats);
    } catch (err) {
      console.error('Failed to load stats:', err);
    }
  }, []);

  const loadWorkflows = useCallback(async () => {
    try {
      const result = await api.listWorkflows();
      setWorkflows(result.workflows);
    } catch (err) {
      console.error('Failed to load workflows:', err);
    }
  }, []);

  useEffect(() => {
    loadProviders();
    loadStats();
    loadWorkflows();
  }, [loadProviders, loadStats, loadWorkflows]);

  const clearMessages = useCallback(() => {
    setError(null);
    setSuccess(null);
  }, []);

  const tabs: { id: Tab; label: string }[] = [
    { id: 'chat', label: 'Chat' },
    { id: 'complete', label: 'Complete' },
    { id: 'embeddings', label: 'Embeddings' },
    { id: 'workflow', label: 'Workflow' },
    { id: 'stats', label: 'Stats' },
  ];

  return (
    <div className="min-h-screen bg-[#0f0f14] pb-12">
      {/* Header */}
      <header className="bg-[#1a1a24] border-b border-[#2d2d3a] px-6 py-4">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold text-gray-100">
            AI Middleware Dashboard
          </h1>
          <div className="flex gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                loadProviders();
                loadStats();
                loadWorkflows();
              }}
            >
              Refresh
            </Button>
          </div>
        </div>
      </header>

      {/* Navigation */}
      <nav className="bg-[#1a1a24] border-b border-[#2d2d3a] px-6">
        <div className="flex gap-1">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                clearMessages();
              }}
              className={`px-4 py-3 text-sm font-medium transition-colors ${
                activeTab === tab.id
                  ? 'text-[#6366f1] border-b-2 border-[#6366f1]'
                  : 'text-gray-400 hover:text-gray-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </nav>

      {/* Messages */}
      {error && (
        <div className="mx-6 mt-4 p-3 bg-[#f04848]/20 border border-[#f04848] rounded-lg text-[#f04848]">
          {error}
          <button onClick={() => setError(null)} className="ml-2 font-bold">
            ×
          </button>
        </div>
      )}
      {success && (
        <div className="mx-6 mt-4 p-3 bg-[#22c981]/20 border border-[#22c981] rounded-lg text-[#22c981]">
          {success}
          <button onClick={() => setSuccess(null)} className="ml-2 font-bold">
            ×
          </button>
        </div>
      )}

      {/* Main Content */}
      <main className="p-6">
        <div className="max-w-6xl mx-auto">
          {activeTab === 'chat' && (
            <ChatPanel
              providers={providers}
              onError={setError}
            />
          )}
          {activeTab === 'complete' && (
            <CompletionPanel
              providers={providers}
              onError={setError}
            />
          )}
          {activeTab === 'embeddings' && (
            <EmbeddingsPanel
              providers={providers}
              onError={setError}
            />
          )}
          {activeTab === 'workflow' && (
            <WorkflowPanel
              workflows={workflows}
              onRefresh={loadWorkflows}
              onError={setError}
              onSuccess={setSuccess}
            />
          )}
          {activeTab === 'stats' && <StatsPanel stats={stats} />}
        </div>
      </main>

      {/* Footer */}
      <footer className="fixed bottom-0 left-0 right-0 bg-[#1a1a24] border-t border-[#2d2d3a] px-6 py-2">
        <div className="text-sm text-gray-500">
          Connected to: {Object.keys(providers).length > 0 ? Object.keys(providers).join(', ') : 'No providers'}
        </div>
      </footer>
    </div>
  );
}

export default App;