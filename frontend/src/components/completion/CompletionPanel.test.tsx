import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { CompletionPanel } from './CompletionPanel';

const mockProviders = {
  openai: [
    { id: 'gpt-4', name: 'GPT-4', provider: 'openai' },
  ],
  anthropic: [
    { id: 'claude-3', name: 'Claude 3', provider: 'anthropic' },
  ],
  local: [],
};

describe('CompletionPanel', () => {
  it('renders provider and model selectors', async () => {
    render(<CompletionPanel providers={mockProviders} />);

    expect(screen.getByText('Provider')).toBeInTheDocument();
    expect(screen.getByText('Model')).toBeInTheDocument();
  });

  it('has prompt input', () => {
    render(<CompletionPanel providers={mockProviders} />);

    expect(screen.getByPlaceholderText('Enter your prompt...')).toBeInTheDocument();
  });

  it('has generate button', () => {
    render(<CompletionPanel providers={mockProviders} />);

    expect(screen.getByRole('button', { name: /generate/i })).toBeInTheDocument();
  });

  it('has parameter controls', () => {
    render(<CompletionPanel providers={mockProviders} />);

    expect(screen.getByText(/Temperature/)).toBeInTheDocument();
  });
});