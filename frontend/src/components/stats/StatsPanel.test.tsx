import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StatsPanel } from './StatsPanel';

const mockStats = {
  total_requests: 150,
  total_tokens: 50000,
  prompt_tokens: 35000,
  completion_tokens: 15000,
  by_provider: {
    openai: { requests: 100, tokens: 35000 },
    anthropic: { requests: 50, tokens: 15000 },
  },
  by_model: {
    'gpt-4': { requests: 80, tokens: 28000 },
    'claude-3': { requests: 50, tokens: 15000 },
  },
};

describe('StatsPanel', () => {
  it('renders stats cards', () => {
    render(<StatsPanel stats={mockStats} />);

    expect(screen.getByText('Total Requests')).toBeInTheDocument();
    expect(screen.getByText('Total Tokens')).toBeInTheDocument();
  });

  it('displays correct values', () => {
    render(<StatsPanel stats={mockStats} />);

    expect(screen.getByText('150')).toBeInTheDocument();
    expect(screen.getByText('50,000')).toBeInTheDocument();
  });

  it('shows provider breakdown', () => {
    render(<StatsPanel stats={mockStats} />);

    expect(screen.getByText('By Provider')).toBeInTheDocument();
  });
});