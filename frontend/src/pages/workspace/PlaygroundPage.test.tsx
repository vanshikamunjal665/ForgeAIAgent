import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { PlaygroundPage } from './PlaygroundPage';

const mocks = vi.hoisted(() => ({
  runs: vi.fn(),
  run: vi.fn(),
  chat: vi.fn(),
}));

vi.mock('../../lib/api', () => ({
  STATIC_MODE: false,
  api: { runs: mocks.runs, run: mocks.run, chat: mocks.chat },
  ApiError: class ApiError extends Error {},
}));

describe('PlaygroundPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.runs.mockResolvedValue([
      { run_id: 'forgeai-test', status: 'COMPLETED', model: 'qwen3.5:4b', score: 0.9, run_dir: '/demos/hr_policy/run' },
    ]);
    mocks.run.mockResolvedValue({
      run_id: 'forgeai-test',
      status: 'COMPLETED',
      model: 'qwen3.5:4b',
      agent: {
        agent_name: 'Test Agent',
        selected_tools: [],
        must_refuse: ['Legal advice'],
        output_contract: { citation_format: 'doc_id#chunk_id', max_words: 180, refusal_phrase: 'I cannot answer that.' },
      },
      final: { overall_score: 0.9, total_cases: 20 },
      evals: { cases: [{ case_id: 'E001', question: 'What is covered?' }] },
    });
    mocks.chat.mockResolvedValue({
      agent_name: 'Test Agent',
      answer: 'Grounded answer',
      citations: ['policy#c001'],
      refused: false,
      refusal_reason: '',
      tool_used: 'none',
      tool_results: {},
      retrieved_sources: ['policy'],
      evidence_text: 'Evidence excerpt',
      error: '',
    });
  });

  it('asks the selected run and displays real response evidence', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={['/app/playground?run=forgeai-test']}>
        <PlaygroundPage />
      </MemoryRouter>,
    );

    const suggestion = await screen.findByRole('button', { name: 'What is covered?' });
    await user.click(suggestion);
    await user.click(screen.getByRole('button', { name: /Ask agent/i }));

    expect(await screen.findByText('Grounded answer')).toBeInTheDocument();
    expect(screen.getByText('policy#c001')).toBeInTheDocument();
    expect(mocks.chat).toHaveBeenCalledWith('forgeai-test', 'What is covered?');
  });

  it('asks a typed question without calling the API when empty', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={['/app/playground?run=forgeai-test']}>
        <PlaygroundPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('No questions yet')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Ask agent/i })).toBeDisabled();
    await user.type(screen.getByPlaceholderText(/Ask a question covered/i), 'Tell me about leave.');
    await user.click(screen.getByRole('button', { name: /Ask agent/i }));

    expect(await screen.findByText('Grounded answer')).toBeInTheDocument();
    expect(mocks.chat).toHaveBeenCalledWith('forgeai-test', 'Tell me about leave.');
  });
});
