import { describe, it, expect } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { ChatPanel } from './ChatPanel';

const mockProviders = {
  openai: [
    { id: 'gpt-4', name: 'GPT-4', provider: 'openai' },
    { id: 'gpt-3.5-turbo', name: 'GPT-3.5', provider: 'openai' },
  ],
  anthropic: [
    { id: 'claude-3', name: 'Claude 3', provider: 'anthropic' },
  ],
  local: [
    { id: 'llama2', name: 'Llama2', provider: 'local' },
  ],
};

describe('ChatPanel', () => {
  it('renders provider and model selectors', async () => {
    render(<ChatPanel providers={mockProviders} />);

    await waitFor(() => {
      expect(screen.getByText('Provider')).toBeInTheDocument();
      expect(screen.getByText('Model')).toBeInTheDocument();
    });
  });

  it('shows message input area', async () => {
    render(<ChatPanel providers={mockProviders} />);

    await waitFor(() => {
      expect(screen.getByPlaceholderText('Type your message...')).toBeInTheDocument();
    });
  });

  it('has send button', async () => {
    render(<ChatPanel providers={mockProviders} />);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /send/i })).toBeInTheDocument();
    });
  });

  it('displays parameter controls', async () => {
    render(<ChatPanel providers={mockProviders} />);

    await waitFor(() => {
      expect(screen.getByText(/Temperature/)).toBeInTheDocument();
      expect(screen.getByText(/Max Tokens/)).toBeInTheDocument();
    });
  });
});