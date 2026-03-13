import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { EmbeddingsPanel } from './EmbeddingsPanel';

const mockProviders = {
  openai: [
    { id: 'text-embedding-3-small', name: 'Embedding 3 Small', provider: 'openai' },
  ],
  anthropic: [],
  local: [],
};

describe('EmbeddingsPanel', () => {
  it('renders provider and model selectors', () => {
    render(<EmbeddingsPanel providers={mockProviders} />);

    expect(screen.getByText('Provider')).toBeInTheDocument();
    expect(screen.getByText('Model')).toBeInTheDocument();
  });

  it('has text input', () => {
    render(<EmbeddingsPanel providers={mockProviders} />);

    expect(screen.getByPlaceholderText('Enter text to embed...')).toBeInTheDocument();
  });

  it('has generate button', () => {
    render(<EmbeddingsPanel providers={mockProviders} />);

    expect(screen.getByRole('button', { name: /generate/i })).toBeInTheDocument();
  });

  it('shows output area', () => {
    render(<EmbeddingsPanel providers={mockProviders} />);

    expect(screen.getByText('Embedding Vector')).toBeInTheDocument();
  });
});