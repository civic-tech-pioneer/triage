/** S323 phone layout guard; tests/regress_S323_long_title.py proves the rendered behaviour (design/TECHNICAL.md section 5). */
// @ts-expect-error Node runtime test utility has no types in the page compilation.
import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
it('s323_ac1_unbroken_titles_wrap_within_panels', () => {
  const css = readFileSync('src/styles.css', 'utf8');
  expect(css).toMatch(/\.panel\s*\{[^}]*overflow-wrap:\s*anywhere/s);
  expect(css).toMatch(/\.items article label\s*\{[^}]*max-width:\s*100%/s);
  expect(css).not.toMatch(/\.panel\s*\{[^}]*min-width:\s*0/s);
});
