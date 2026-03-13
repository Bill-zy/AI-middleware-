import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { TextArea } from './TextArea';

describe('TextArea', () => {
  it('renders with placeholder', () => {
    render(<TextArea placeholder="Enter text here" />);
    expect(screen.getByPlaceholderText('Enter text here')).toBeInTheDocument();
  });

  it('renders with label', () => {
    render(<TextArea label="Prompt" placeholder="Enter prompt" />);
    expect(screen.getByText('Prompt')).toBeInTheDocument();
  });

  it('applies custom rows', () => {
    render(<TextArea rows={10} placeholder="Many rows" />);
    expect(document.querySelector('textarea')).toHaveAttribute('rows', '10');
  });

  it('handles value and onChange props', () => {
    const onChange = () => {};
    render(<TextArea value="test" onChange={onChange} placeholder="Type here" />);
    const textarea = screen.getByPlaceholderText('Type here') as HTMLTextAreaElement;
    expect(textarea.value).toBe('test');
    expect(textarea.onchange).toBeDefined();
  });
});