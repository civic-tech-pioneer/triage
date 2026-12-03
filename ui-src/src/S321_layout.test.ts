/** S321 Compare layout guard, owned by design/TECHNICAL.md section 5. */
// @ts-expect-error Node runtime test utility has no types in the page compilation.
import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
it('ac1_compare_selects_have_a_shrinking_width_at_375_and_1280', () => {
  const css = readFileSync('src/styles.css', 'utf8');
  expect(css).toMatch(/\.grid > \.panel\s*\{\s*min-width:\s*0/);
  expect(css).toMatch(/\.compare select\s*\{[^}]*width:\s*100%;\s*max-width:\s*100%/);
});
