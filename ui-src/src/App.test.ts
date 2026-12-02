/** Tests the file boundary and copy output, owned by design/TECHNICAL.md section 5. */
import { describe, expect, it } from 'vitest';
import { checkSourceCallSize, readMarkdown } from './App';

describe('picked source and copy output', () => {
  it('ac1_rejects_files_above_call_budget_before_reading', async () => {
    let read = false;
    const file = { size: 1_000_001, text: async () => { read = true; return ''; } } as File;
    await expect(readMarkdown(file)).rejects.toThrow('1,000,000 byte');
    expect(read).toBe(false);
  });
  it('ac1_checks_encoded_request_including_escaped_markdown', () => {
    expect(() => checkSourceCallSize({ markdown: '\n'.repeat(500_000) })).toThrow('call limit');
  });
});
