/** S321 Compare layout guard, owned by design/TECHNICAL.md section 5. */
// @ts-expect-error Node runtime test utility has no types in the page compilation.
import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
it('ac1_compare_selects_use_full_panel_width', () => {
  const css = readFileSync('src/styles.css', 'utf8');
  const rules = [...css.matchAll(/\.compare select\s*\{([^}]*)\}/g)];
  const widths = [...(rules.at(-1)?.[1] ?? '').matchAll(/(?:^|;)\s*width:\s*([^;]+);/g)];
  expect(widths.at(-1)?.[1].trim()).toBe('100%');
});
