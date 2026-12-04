import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { build } from 'esbuild';

const output = 'assets/catalog-tools.js';
const result = await build({
  entryPoints: ['catalog-tools.jsx'],
  outfile: output,
  bundle: true,
  minify: true,
  jsx: 'automatic',
  legalComments: 'eof',
  write: false,
});
const bundle = result.outputFiles[0].contents;

if (process.argv.includes('--check')) {
  if (!(await readFile(output)).equals(Buffer.from(bundle))) {
    throw new Error('首页 Glisse 资源未同步，请运行 npm run build:home。');
  }
} else {
  await mkdir('assets', { recursive: true });
  await writeFile(output, bundle);
}
