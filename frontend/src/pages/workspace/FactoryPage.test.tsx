import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { FactoryPage } from './FactoryPage';

describe('FactoryPage', () => {
  it('moves from brief to documents and requires a file before continuing', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <FactoryPage />
      </MemoryRouter>,
    );

    const next = screen.getByRole('button', { name: /Continue to documents/i });
    expect(next).toBeDisabled();
    await user.type(screen.getByPlaceholderText(/Build a procurement assistant/i), 'Build a policy assistant that refuses legal advice.');
    expect(next).toBeEnabled();
    await user.click(next);

    expect(await screen.findByText('Drop documents here')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Continue to intake/i })).toBeDisabled();
  });

  it('does not reveal later steps before a preview exists', () => {
    render(
      <MemoryRouter>
        <FactoryPage />
      </MemoryRouter>,
    );
    expect(screen.getByRole('button', { name: /Groundability/i })).toBeDisabled();
    expect(screen.getByRole('button', { name: /Results/i })).toBeDisabled();
  });
});
