/** The copied kit matches attitudes main (attitudes design/store/TECHNICAL.md section 6). */
import { expect, test } from 'vitest';
// @ts-expect-error Node runtime test utility has no types in the page compilation.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
const upstream = '../../attitudes/ui-kit/src';
test.runIf(existsSync(upstream))('the copied kit matches attitudes main', () => {
  const files = (root: string) => (readdirSync(root, { recursive: true }) as string[]).filter(file => statSync(`${root}/${file}`).isFile()).sort();
  expect(files('src/kit')).toEqual(files(upstream));
  for (const file of files(upstream)) expect(readFileSync(`src/kit/${file}`)).toEqual(readFileSync(`${upstream}/${file}`));
});
