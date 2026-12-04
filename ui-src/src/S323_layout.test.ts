/** S323 phone layout guard, owned by design/TECHNICAL.md section 5. */
// @ts-expect-error Node runtime test utility has no types in the page compilation.
import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
it('s323_ac1_unbroken_titles_wrap_within_panels', () => {
  const css = readFileSync('src/styles.css', 'utf8');
  expect(css).toMatch(/\.panel\s*\{[^}]*min-width:\s*0/s);
  expect(css).toMatch(/\.link-back[^}]*overflow-wrap:\s*anywhere/s);
  expect(css).toMatch(/\.items article[^}]*overflow-wrap:\s*anywhere/s);
});
