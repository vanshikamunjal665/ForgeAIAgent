import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { MarketingLayout } from './MarketingLayout';

describe('MarketingLayout', () => {
  it('navigates from the marketing site into the workspace', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route element={<MarketingLayout />}>
            <Route path="/" element={<div>Landing content</div>} />
          </Route>
          <Route path="/app" element={<div>Workspace destination</div>} />
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText('Landing content')).toBeInTheDocument();
    const launchLinks = screen.getAllByRole('link', { name: /Launch Factory/i });
    await user.click(launchLinks[0]);
    expect(await screen.findByText('Workspace destination')).toBeInTheDocument();
  });
});
