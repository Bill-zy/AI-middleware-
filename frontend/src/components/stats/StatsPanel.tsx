import { Card } from '../ui';
import type { UsageStats } from '../../types/api';

interface StatsPanelProps {
  stats: UsageStats | null;
}

function formatNumber(num?: number): string {
  return (num ?? 0).toLocaleString();
}

export function StatsPanel({ stats }: StatsPanelProps) {
  if (!stats) {
    return (
      <Card title="Usage Statistics">
        <div className="text-gray-500 text-center py-8">
          Loading statistics...
        </div>
      </Card>
    );
  }

  const providerEntries = Object.entries(stats.by_provider);

  return (
    <Card title="Usage Statistics" className="h-full flex flex-col">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-[#252532] rounded-lg p-4 text-center">
          <div className="text-sm text-gray-400 mb-1">Total Requests</div>
          <div className="text-2xl font-bold text-[#6366f1]">
            {formatNumber(stats.total_requests)}
          </div>
        </div>
        <div className="bg-[#252532] rounded-lg p-4 text-center">
          <div className="text-sm text-gray-400 mb-1">Total Tokens</div>
          <div className="text-2xl font-bold text-[#22c981]">
            {formatNumber(stats.total_tokens)}
          </div>
        </div>
        <div className="bg-[#252532] rounded-lg p-4 text-center">
          <div className="text-sm text-gray-400 mb-1">Prompt Tokens</div>
          <div className="text-2xl font-bold text-gray-100">
            {formatNumber(stats.prompt_tokens)}
          </div>
        </div>
        <div className="bg-[#252532] rounded-lg p-4 text-center">
          <div className="text-sm text-gray-400 mb-1">Completion Tokens</div>
          <div className="text-2xl font-bold text-gray-100">
            {formatNumber(stats.completion_tokens)}
          </div>
        </div>
      </div>

      <div className="flex-1">
        <h4 className="text-base font-semibold mb-3">By Provider</h4>
        <div className="space-y-2">
          {providerEntries.map(([provider, data]) => (
            <div
              key={provider}
              className="flex items-center justify-between bg-[#252532] rounded-lg p-3"
            >
              <div>
                <div className="font-medium capitalize">{provider}</div>
                <div className="text-sm text-gray-500">
                  {formatNumber(data.requests)} requests
                </div>
              </div>
              <div className="text-right">
                <div className="font-medium">{formatNumber(data.tokens)}</div>
                <div className="text-sm text-gray-500">tokens</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}