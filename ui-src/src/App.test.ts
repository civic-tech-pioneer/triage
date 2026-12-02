/** Tests the file boundary and copy output, owned by design/TECHNICAL.md section 5. */
import { describe, expect, it } from 'vitest';
import { readMarkdown } from './App';

describe('picked source and copy output', () => {
  it('ac1_rejects_files_over_one_mib_before_reading', async () => {
    let read = false;
    const file = { size: 1_048_577, text: async () => { read = true; return ''; } } as File;
    await expect(readMarkdown(file)).rejects.toThrow('1 MiB');
    expect(read).toBe(false);
  });
});
