import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { WorkflowPanel } from './WorkflowPanel';

const mockWorkflows = [
  {
    name: 'test-workflow',
    description: 'Test workflow',
    node_count: 3,
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
  },
];

describe('WorkflowPanel', () => {
  it('renders workflow list', () => {
    render(<WorkflowPanel workflows={mockWorkflows} />);

    expect(screen.getByText('Workflow Management')).toBeInTheDocument();
    expect(screen.getByText('test-workflow')).toBeInTheDocument();
  });

  it('has create new button', () => {
    render(<WorkflowPanel workflows={mockWorkflows} />);

    expect(screen.getByRole('button', { name: /new workflow/i })).toBeInTheDocument();
  });

  it('shows workflow actions', () => {
    render(<WorkflowPanel workflows={mockWorkflows} />);

    expect(screen.getByText('Actions')).toBeInTheDocument();
  });
});