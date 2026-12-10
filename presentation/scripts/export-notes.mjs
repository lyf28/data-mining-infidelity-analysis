// Write the speaker notes of the deck to a Markdown script that can be read on GitHub.
// The notes live in the `notes` export of slides/<id>/index.tsx; edit them there and rerun
//   npm run notes
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const slideId = 'dm-final-findings';
const root = fileURLToPath(new URL('..', import.meta.url));
const source = readFileSync(`${root}slides/${slideId}/index.tsx`, 'utf8');
const outPath = `${root}exports/speaker-script.zh-TW.md`;

function between(text, start, end) {
  const i = text.indexOf(start);
  if (i < 0) throw new Error(`missing ${start}`);
  const j = text.indexOf(end, i + start.length);
  if (j < 0) throw new Error(`missing ${end} after ${start}`);
  return text.slice(i + start.length, j);
}

// Page components in deck order.
const pages = between(source, 'export default [', ']')
  .split(',')
  .map((name) => name.trim())
  .filter(Boolean);

// A page's heading: the literal Frame title, else the literal kicker (titles computed from
// the data are template literals), else the first <h1>, else the first element text.
function pageTitle(name) {
  const start = source.indexOf(`const ${name}: Page`);
  if (start < 0) throw new Error(`missing page ${name}`);
  const rest = source.slice(start + 1);
  const next = rest.search(/\n(const |export |\/\/ -)/);
  const body = next < 0 ? rest : rest.slice(0, next);
  const match =
    body.match(/title="([^"]+)"/) ??
    body.match(/kicker="([^"]+)"/) ??
    body.match(/<h1[^>]*>\s*([^<]+?)\s*<\/h1>/) ??
    body.match(/<(?:div|h2|p|span)\b[^>]*>\s*([^<>{}]+?)\s*<\//);
  return match ? match[1] : name;
}

// Notes entries: template literals, quoted strings or undefined.
const notesSource = between(source, 'export const notes: (string | undefined)[] = [', '\n];');
const notes = [...notesSource.matchAll(/`([^`]*)`|'((?:[^'\\]|\\.)*)'|undefined/g)].map(
  (m) => m[1] ?? m[2] ?? null,
);
if (notes.length !== pages.length) {
  throw new Error(`${pages.length} pages but ${notes.length} notes`);
}

// The first line of a note may give its length, optionally marked as skippable:
//   〔約 40 秒〕  or  〔約 35 秒〕（可略過）
let totalSeconds = 0;
let skippableSeconds = 0;
const skippable = [];
const sections = pages.map((name, i) => {
  const lines = (notes[i] ?? '').trim().split('\n');
  const timing = lines[0]?.match(/^〔約 (\d+) 秒〕(（可略過）)?$/);
  if (timing) {
    totalSeconds += Number(timing[1]);
    if (timing[2]) {
      skippableSeconds += Number(timing[1]);
      skippable.push(i + 1);
    }
    lines.shift();
  }
  const time = timing ? `（約 ${timing[1]} 秒${timing[2] ? '，可略過' : ''}）` : '';
  const body = lines.filter((line) => line.trim()).join('\n\n');
  return `## ${String(i + 1).padStart(2, '0')}. ${pageTitle(name)}${time}\n\n${body || '（沒有講稿）'}\n`;
});

const clock = (t) => `${Math.floor(t / 60)} 分 ${t % 60} 秒`;
const short = skippable.length
  ? `；跳過標「可略過」的第 ${skippable.join('、')} 頁約 ${clock(totalSeconds - skippableSeconds)}`
  : '';
const header = `# 講稿草稿：哪些條件和外遇有關？

> 由 \`slides/${slideId}/index.tsx\` 的 \`notes\` 產生，請改那裡再執行 \`npm run notes\`。
> 簡報模式按 \`p\` 開講者檢視，也會看到同一份講稿。
> 全部約 ${clock(totalSeconds)}${short}。沒有標時間的是附錄，問答時使用。
`;
writeFileSync(outPath, `${header}\n${sections.join('\n')}`);
console.log(`wrote ${outPath} (${pages.length} pages, ${clock(totalSeconds)}, skippable ${skippable.join(',')})`);
