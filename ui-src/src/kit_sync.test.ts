/** The copied kit matches attitudes main (design/TECHNICAL.md section 6). */
import { expect, test } from 'vitest';
// @ts-expect-error Node runtime test utility has no types in the page compilation.
import { existsSync, readFileSync } from 'node:fs';
const upstream = '../../attitudes/ui-kit/src';
test.runIf(existsSync(upstream))('the copied kit matches attitudes main', () => {
  for (const file of ['index.tsx', 'tokens.css']) expect(readFileSync(`src/kit/${file}`, 'utf8')).toBe(readFileSync(`${upstream}/${file}`, 'utf8'));
});
