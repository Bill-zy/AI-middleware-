import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Input } from './Input';

describe('Input', () => {
  it('renders with placeholder', () => {
    render(<Input placeholder="Enter text" />);
    expect(screen.getByPlaceholderText('Enter text')).toBeInTheDocument();
  });

  it('renders with label', () => {
    render(<Input label="Username" placeholder="Enter username" />);
    expect(screen.getByText('Username')).toBeInTheDocument();
  });

  it('handles value and onChange props', () => {
    const onChange = () => {};
    render(<Input value="test" onChange={onChange} placeholder="Type here" />);
    const input = screen.getByPlaceholderText('Type here') as HTMLInputElement;
    expect(input.value).toBe('test');
    expect(input.onchange).toBeDefined();
  });

  it('applies error styling', () => {
    render(<Input error placeholder="Invalid input" />);
    expect(document.querySelector('input')).toHaveClass('border-[#f04848]');
  });

  it('applies disabled state', () => {
    render(<Input disabled placeholder="Disabled" />);
    expect(screen.getByPlaceholderText('Disabled')).toBeDisabled();
  });
});