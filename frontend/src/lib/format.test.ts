import { describe, expect, it } from 'vitest';
import { bytes, cx, percent, score, statusTone } from './format';

describe('format helpers', () => {
  it('formats scores and percentages without inventing values', () => {
    expect(score(0.84561)).toBe('0.846');
    expect(score(null)).toBe('—');
    expect(percent(0.86)).toBe('86%');
    expect(percent(undefined)).toBe('—');
  });

  it('formats byte sizes', () => {
    expect(bytes(0)).toBe('0 B');
    expect(bytes(512)).toBe('512 B');
    expect(bytes(2048)).toBe('2.0 KB');
    expect(bytes(3 * 1024 * 1024)).toBe('3.0 MB');
    expect(bytes(undefined)).toBe('—');
  });

  it('joins conditional class names', () => {
    expect(cx('a', false, null, 'b', undefined)).toBe('a b');
  });

  it('maps engine statuses to visual tones', () => {
    expect(statusTone('COMPLETED')).toBe('success');
    expect(statusTone('BLOCKED')).toBe('danger');
    expect(statusTone('PARTIAL')).toBe('warning');
    expect(statusTone('UNKNOWN')).toBe('info');
  });
});
