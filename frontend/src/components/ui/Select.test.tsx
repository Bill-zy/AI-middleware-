import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Select } from './Select';

describe('Select', () => {
  const options = [
    { value: 'gpt-4', label: 'GPT-4' },
    { value: 'gpt-3.5', label: 'GPT-3.5' },
    { value: 'claude', label: 'Claude' },
  ];

  it('renders with label', () => {
    render(<Select label="Model" options={options} value="gpt-4" onChange={() => {}} />);
    expect(screen.getByText('Model')).toBeInTheDocument();
  });

  it('renders all options', () => {
    render(<Select options={options} value="gpt-4" onChange={() => {}} />);
    expect(screen.getByText('GPT-4')).toBeInTheDocument();
    expect(screen.getByText('GPT-3.5')).toBeInTheDocument();
    expect(screen.getByText('Claude')).toBeInTheDocument();
  });

  it('shows selected value', () => {
    render(<Select options={options} value="gpt-3.5" onChange={() => {}} />);
    const select = document.querySelector('select') as HTMLSelectElement;
    expect(select.value).toBe('gpt-3.5');
  });

  it('handles change events', () => {
    let selected = 'gpt-4';
    render(
      <Select
        options={options}
        value={selected}
        onChange={(e) => { selected = e.target.value; }}
      />
    );
    const select = document.querySelector('select') as HTMLSelectElement;
    select.value = 'claude';
    select.dispatchEvent(new Event('change', { bubbles: true }));
    expect(selected).toBe('claude');
  });
});