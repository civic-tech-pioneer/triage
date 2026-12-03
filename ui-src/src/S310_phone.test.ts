/** S310 regression: on a phone an opened row's ratings table widens the page, owned by design/TECHNICAL.md section 5. */
// @ts-expect-error Node runtime test utility has no types in the page compilation.
import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
it('regress_S310_phone_detail_overflow', () => {
  const css = readFileSync('src/styles.css', 'utf8');
  const narrow = css.match(/@media \(max-width: 800px\) \{([^@]*)\}/)?.[1] ?? '';
  const columnCanShrink = /\.grid\s*\{[^}]*grid-template-columns:\s*minmax\(0,\s*1fr\)/.test(narrow)
    || /\.grid\s*>\s*\*\s*\{[^}]*min-width:\s*0/.test(css)
    || /\.panel\s*\{[^}]*min-width:\s*0/.test(css);
  expect(columnCanShrink, 'the narrow .grid column must be able to shrink below the ratings table').toBe(true);
});
