import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import StatePanel from '../StatePanel';

describe('StatePanel', () => {
  it('renders status role for loading and empty variants', () => {
    const { rerender } = render(<StatePanel variant="loading" title="Loading rates" />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading rates');

    rerender(
      <StatePanel variant="empty" title="No data yet" message="Run ingestion to populate." />,
    );
    const status = screen.getByRole('status');
    expect(status).toHaveTextContent('No data yet');
    expect(status).toHaveTextContent('Run ingestion to populate.');
  });

  it('renders alert role and wires retry button for error variant', () => {
    const onRetry = vi.fn();
    render(
      <StatePanel
        variant="error"
        title="Backend unreachable"
        message="Connection refused"
        onRetry={onRetry}
        retryLabel="Reconnect"
      />,
    );

    const alert = screen.getByRole('alert');
    expect(alert).toHaveTextContent('Backend unreachable');
    expect(alert).toHaveTextContent('Connection refused');

    fireEvent.click(screen.getByRole('button', { name: 'Reconnect' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
