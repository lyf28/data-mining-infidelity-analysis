import type { DesignSystem, Page, SlideMeta } from '@open-slide/core';
import { useSlidePageNumber } from '@open-slide/core';
import type { CSSProperties, ReactNode } from 'react';
import candidates from './assets/e_candidates.json';
import data from './assets/data.json';

// 資料探勘期末專題：哪些條件和外遇有關？
// Every number on these pages is read from ./assets/data.json and ./assets/e_candidates.json,
// which `python scripts/presentation_data.py` writes from the repository's committed results.
// Only the speaker notes at the end repeat numbers as plain text.

// ---------------------------------------------------------------- fonts

// Subsets of Noto Serif TC, Noto Sans TC and JetBrains Mono (SIL OFL 1.1, licences in
// ./assets/fonts/) with the characters used here; `npm run fonts` rebuilds them.
const FONT_FILES = {
  serif: new URL('./assets/fonts/deck-serif-tc.woff2', import.meta.url).href,
  sans: new URL('./assets/fonts/deck-sans-tc.woff2', import.meta.url).href,
  mono: new URL('./assets/fonts/deck-mono.woff2', import.meta.url).href,
};
const FONT_STYLE_ID = 'osd-fonts-dm-final-findings';
const fontCss = `
@font-face { font-family: 'Deck Serif TC'; src: url(${FONT_FILES.serif}) format('woff2'); font-weight: 200 900; font-display: block; }
@font-face { font-family: 'Deck Sans TC'; src: url(${FONT_FILES.sans}) format('woff2'); font-weight: 100 900; font-display: block; }
@font-face { font-family: 'Deck Mono'; src: url(${FONT_FILES.mono}) format('woff2'); font-weight: 100 800; font-display: block; }
`;
if (typeof document !== 'undefined') {
  let style = document.getElementById(FONT_STYLE_ID);
  if (!style) {
    style = document.createElement('style');
    style.id = FONT_STYLE_ID;
    document.head.appendChild(style);
  }
  if (style.textContent !== fontCss) style.textContent = fontCss;
}

// ---------------------------------------------------------------- design tokens

const C = {
  paper: '#F4F0E8',
  paper2: '#EAE4D8',
  ink: '#1D1A16',
  ink2: '#57514A',
  ink3: '#8A8278',
  rule: '#CBC3B4',
  grid: '#E1DACD',
  // Data colours, checked for colour-vision deficiency on the paper colour.
  risk: '#B8401F',
  protect: '#1F5FA3',
  ochre: '#A07A1A',
  riskSoft: '#E4B9AA',
  protectSoft: '#B3C8E1',
  mark: '#F2D35E',
};
const F = {
  serif: '"Deck Serif TC", "Noto Serif TC", "Noto Serif CJK TC", "Source Han Serif TC", "PMingLiU", serif',
  sans: '"Deck Sans TC", "Noto Sans TC", "Noto Sans CJK TC", "Microsoft JhengHei", "PingFang TC", sans-serif',
  mono: '"Deck Mono", "JetBrains Mono", "Deck Sans TC", "Noto Sans CJK TC", "Microsoft JhengHei", monospace',
};

export const design: DesignSystem = {
  palette: { bg: C.paper, text: C.ink, accent: C.risk },
  fonts: { display: F.serif, body: F.sans },
  typeScale: { hero: 128, body: 28 },
  radius: 0,
};

const PAD = 120;
const BODY = 262; // body top under a one-line title
const BODY_LEDE = 322; // body top under a title and a one-line lede

// ---------------------------------------------------------------- data helpers

type Rule = (typeof data.rules)[number];
const RULES: Record<string, Rule> = Object.fromEntries(data.rules.map((r) => [r.rule_id, r]));
const rule = (id: string): Rule => RULES[id];
const num = (x: number | null | undefined): number => (x === null || x === undefined ? Number.NaN : x);
const mined = data.rules.filter((r) => r.source === 'C' || r.source === 'E');

const median = (values: number[]) => {
  const s = [...values].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

const pct = (x: number, d = 1) => `${(x * 100).toFixed(d)}%`;
const fx = (x: number, d = 2) => x.toFixed(d);
const int = (x: number) => Math.round(x).toLocaleString('en-US');
const ci = (lo: number, hi: number, d = 2) => `[${lo.toFixed(d)}, ${hi.toFixed(d)}]`;
/** A p-value; small ones as 1.2 × 10^-7 with a real superscript (the fonts have no superscript minus). */
const pval = (p: number): ReactNode => {
  if (p >= 0.001) return p.toFixed(p >= 0.1 ? 2 : 3);
  const [m, e] = p.toExponential(1).split('e');
  return (
    <span style={{ whiteSpace: 'nowrap' }}>
      {m} × 10<sup style={{ fontSize: '0.68em', lineHeight: 0, verticalAlign: '0.5em' }}>−{Math.abs(Number(e))}</sup>
    </span>
  );
};
const pad2 = (n: number) => String(n).padStart(2, '0');

// Column and value labels for rule notation, e.g. {婚姻=不太快樂, 性別=男} ⇒ 外遇.
const COLUMN: Record<string, string> = {
  sex: '性別', age_group: '年齡', marriage_happiness: '婚姻', life_happiness: '生活',
  religiosity_3: '上教堂', religion: '宗教', children_3: '小孩', has_children: '有小孩',
  education_3: '教育', income_3: '收入', prestige_3: '職業聲望', work_status: '工作',
  race: '種族', marital_now: '婚姻狀態', ever_divorced: '曾離婚', attitude: '外遇態度',
  same_religion: '配偶宗教', spouse_edu_gap: '配偶教育', era: '年代', cohort_group: '世代',
};
const VALUE: Record<string, string> = {
  '低(幾乎不去教堂)': '幾乎不去', '中(偶爾去)': '偶爾去', '高(幾乎每週去)': '幾乎每週', '無收入或未回答': '無收入或未答',
};

type Item = { c: string; v: string };
const items = (text: string): Item[] =>
  text
    ? text.split('&').map((s) => s.trim()).filter(Boolean).map((s) => {
        const [c, v] = s.split('=');
        return { c, v };
      })
    : [];

const phrase = ({ c, v }: Item): string => {
  switch (c) {
    case 'sex': return v === '男' ? '男性' : '女性';
    case 'marriage_happiness': return `婚姻${v}`;
    case 'life_happiness': return `生活${v}`;
    case 'religiosity_3': return v.startsWith('低') ? '幾乎不去教堂' : v.startsWith('中') ? '偶爾去教堂' : '每週上教堂';
    case 'children_3': return v === '沒有' ? '沒有小孩' : v === '1到2個' ? '1–2 個小孩' : '3 個以上小孩';
    case 'has_children': return v === '有' ? '有小孩' : '沒有小孩';
    case 'age_group': return v.replace(/^(\d+)-(\d+)歲$/, '$1–$2 歲').replace(/^(\d+)歲/, '$1 歲');
    case 'income_3': return v === '無收入或未回答' ? '無收入或未答' : `${v}收入`;
    case 'prestige_3': return `職業聲望${v}`;
    case 'work_status': return v === '其他' ? '其他工作狀態' : v;
    case 'race': return v === '其他' ? '其他種族' : v;
    case 'same_religion': return v === '不同' ? '配偶不同宗教' : '配偶同宗教';
    case 'spouse_edu_gap': return v === '相同' ? '配偶教育相同' : v === '配偶較高' ? '配偶教育較高' : '配偶教育較低';
    case 'marital_now': return v === '已婚' ? '目前已婚' : v;
    case 'ever_divorced': return v === '是' ? '曾離婚' : '沒離過婚';
    case 'attitude': return `認為外遇${v}`;
    default: return v;
  }
};
const rulePhrase = (text: string) => items(text).map(phrase).join('＋');
const popPhrase = (pop: string) =>
  !pop ? '全體' : pop.includes('sex=男') ? '已婚男性' : pop.includes('sex=女') ? '已婚女性' : '已婚者';
const shortValue = (v: string) => VALUE[v] ?? v;

// ---------------------------------------------------------------- shared components

const Frame = ({ section, source, children, plain = false }: {
  section?: string;
  source?: string;
  children: ReactNode;
  plain?: boolean;
}) => {
  const { current, total } = useSlidePageNumber();
  return (
    <div style={{ position: 'relative', width: '100%', height: '100%', background: C.paper, color: C.ink, fontFamily: F.sans }}>
      {!plain && (
        <div style={{ position: 'absolute', left: PAD, right: PAD, top: 44, display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', fontSize: 19, color: C.ink3 }}>
          <span style={{ fontFamily: F.mono, letterSpacing: '0.04em' }}>{section}</span>
          <span>哪些條件和外遇有關？</span>
        </div>
      )}
      {children}
      <div data-role="footer" style={{ position: 'absolute', left: PAD, right: PAD, bottom: 34, display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', fontFamily: F.mono, fontSize: 17, color: C.ink3 }}>
        <span>{source ?? ''}</span>
        <span style={{ fontSize: 19, color: C.ink2 }}>{pad2(current)} / {pad2(total)}</span>
      </div>
    </div>
  );
};

const Head = ({ kicker, title, lede }: { kicker: string; title: string; lede?: ReactNode }) => (
  <div style={{ position: 'absolute', left: PAD, right: PAD, top: 112 }}>
    <div style={{ fontFamily: F.mono, fontSize: 22, fontWeight: 500, color: C.ochre, letterSpacing: '0.06em', lineHeight: 1.35 }}>{kicker}</div>
    <h2 style={{ margin: '14px 0 0', fontFamily: F.serif, fontWeight: 700, fontSize: 58, lineHeight: 1.22, letterSpacing: '0.01em' }}>{title}</h2>
    {lede && <p style={{ margin: '14px 0 0', fontSize: 28, lineHeight: 1.5, color: C.ink2, maxWidth: 1600 }}>{lede}</p>}
  </div>
);

const Body = ({ top = BODY, children, style }: { top?: number; children: ReactNode; style?: CSSProperties }) => (
  <div style={{ position: 'absolute', left: PAD, right: PAD, top, bottom: 92, ...style }}>{children}</div>
);

const Side = ({ children, style }: { children: ReactNode; style?: CSSProperties }) => (
  <div style={{ borderLeft: `3px solid ${C.ochre}`, paddingLeft: 22, fontSize: 25, lineHeight: 1.6, color: C.ink2, ...style }}>{children}</div>
);

const Mark = ({ children }: { children: ReactNode }) => (
  <span style={{ background: `linear-gradient(transparent 55%, ${C.mark} 55%, ${C.mark} 92%, transparent 92%)`, padding: '0 2px', whiteSpace: 'nowrap' }}>{children}</span>
);

const Mono = ({ children, size, color, weight }: { children: ReactNode; size?: number; color?: string; weight?: number }) => (
  <span style={{ fontFamily: F.mono, fontSize: size, color, fontWeight: weight, whiteSpace: 'nowrap' }}>{children}</span>
);

/** Rule notation: {婚姻=不太快樂, 性別=男} ⇒ 外遇 */
const RuleText = ({ text, size = 22, color = C.ink, arrow = true, wrap = false }: { text: string; size?: number; color?: string; arrow?: boolean; wrap?: boolean }) => (
  <span style={{ fontFamily: F.mono, fontSize: size, color, whiteSpace: wrap ? 'normal' : 'nowrap' }}>
    {'{'}
    {items(text).map((it, i) => (
      <span key={i}>
        {i ? ', ' : ''}
        <span style={{ whiteSpace: 'nowrap' }}>
          <span style={{ color: C.ink2 }}>{COLUMN[it.c] ?? it.c}=</span>
          <span style={{ fontWeight: 600 }}>{shortValue(it.v)}</span>
        </span>
      </span>
    ))}
    {'}'}
    {arrow && <span style={{ color: C.ink3 }}> ⇒ 外遇</span>}
  </span>
);

/** A small label with a coloured marker, used as a legend entry. */
const Key = ({ color, label, shape = 'dot', hollow = false }: { color: string; label: string; shape?: 'dot' | 'square' | 'line'; hollow?: boolean }) => (
  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10, marginRight: 30, fontSize: 21, color: C.ink2 }}>
    <svg width={shape === 'line' ? 30 : 16} height={16}>
      {shape === 'dot' && <circle cx={8} cy={8} r={6} fill={hollow ? C.paper : color} stroke={color} strokeWidth={2} />}
      {shape === 'square' && <rect x={2} y={2} width={12} height={12} fill={hollow ? C.paper : color} stroke={color} strokeWidth={2} />}
      {shape === 'line' && <line x1={0} y1={8} x2={30} y2={8} stroke={color} strokeWidth={3} />}
    </svg>
    {label}
  </span>
);

// Booktabs-style table: heavy rules at the top and bottom, a light one under the header.
type Col<T> = { label: ReactNode; width: number; align?: 'left' | 'right' | 'center'; mono?: boolean; render: (row: T, i: number) => ReactNode };
function Table<T>({ cols, rows, size = 24, rowHeight = 52, headSize = 19, stripe }: {
  cols: Col<T>[];
  rows: T[];
  size?: number;
  rowHeight?: number;
  headSize?: number;
  stripe?: (row: T, i: number) => boolean;
}) {
  return (
    <div style={{ borderTop: `2.5px solid ${C.ink}`, borderBottom: `2.5px solid ${C.ink}` }}>
      <div style={{ display: 'flex', borderBottom: `1px solid ${C.ink2}`, padding: '10px 0 8px' }}>
        {cols.map((c, j) => (
          <div key={j} style={{ width: c.width, flex: 'none', textAlign: c.align ?? 'left', fontSize: headSize, color: C.ink2, fontWeight: 500, lineHeight: 1.3, padding: '0 8px' }}>{c.label}</div>
        ))}
      </div>
      {rows.map((row, i) => (
        <div key={i} style={{ display: 'flex', alignItems: 'center', minHeight: rowHeight, borderTop: i ? `1px solid ${C.grid}` : undefined, background: stripe?.(row, i) ? C.paper2 : undefined }}>
          {cols.map((c, j) => (
            <div key={j} style={{ width: c.width, flex: 'none', textAlign: c.align ?? 'left', fontSize: size, lineHeight: 1.3, padding: '0 8px', fontFamily: c.mono ? F.mono : undefined }}>{c.render(row, i)}</div>
          ))}
        </div>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------- chart helpers

type Scale = (v: number) => number;
const lin = (d0: number, d1: number, r0: number, r1: number): Scale => (v) => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);
const log = (d0: number, d1: number, r0: number, r1: number): Scale => (v) =>
  r0 + ((Math.log(v) - Math.log(d0)) / (Math.log(d1) - Math.log(d0))) * (r1 - r0);
const LIFT_TICKS = [0.05, 0.1, 0.25, 0.5, 1, 2, 4];
const svgText = (size: number, color: string = C.ink2, family: string = F.mono): CSSProperties => ({ fontFamily: family, fontSize: size, fill: color });

/** One row of a dot-and-interval chart: discovery (hollow) and holdout (filled) lifts. */
const Dumbbell = ({ x, y, from, to, lo, hi, color }: { x: Scale; y: number; from: number; to: number; lo: number; hi: number; color: string }) => (
  <g>
    <line x1={x(lo)} x2={x(hi)} y1={y} y2={y} stroke={color} strokeOpacity={0.45} strokeWidth={4} strokeLinecap="round" />
    <line x1={x(from)} x2={x(to)} y1={y} y2={y} stroke={C.ink3} strokeWidth={1.5} strokeDasharray="3 3" />
    <circle cx={x(from)} cy={y} r={7} fill={C.paper} stroke={C.ink2} strokeWidth={2} />
    <circle cx={x(to)} cy={y} r={8} fill={color} stroke={C.paper} strokeWidth={1.5} />
  </g>
);

const dirColor = (direction: string) => (direction === 'risk' ? C.risk : C.protect);

// ================================================================= pages

// ---------------------------------------------------------------- cover

const Cover: Page = () => {
  const cRules = data.rules.filter((r) => r.source === 'C');
  const risk = cRules.filter((r) => r.direction === 'risk').sort((a, b) => b.discovery_lift - a.discovery_lift).slice(0, 7);
  const prot = cRules.filter((r) => r.direction === 'protective').sort((a, b) => b.discovery_lift - a.discovery_lift).slice(-6);
  const total = data.surveys.filter((s) => s.sex === '全部' || s.survey === '1974 Redbook').reduce((sum, s) => sum + s.n, 0);
  const surveys = [
    { name: 'GSS 1991–2022', row: data.surveys.find((s) => s.survey === 'GSS 1991-2022' && s.sex === '全部')! },
    { name: '1969 Psychology Today', row: data.surveys.find((s) => s.survey === '1969 Psychology Today' && s.sex === '全部')! },
    { name: '1974 Redbook', row: data.surveys.find((s) => s.survey === '1974 Redbook')! },
  ];
  const line = (r: Rule, i: number, fade: number) => (
    <div key={r.rule_id} style={{ display: 'flex', justifyContent: 'space-between', gap: 16, opacity: fade, lineHeight: 1.85 }}>
      <span><RuleText text={r.antecedent} size={17} arrow={false} /></span>
      <span style={{ fontFamily: F.mono, fontSize: 18, fontWeight: 600, color: dirColor(r.direction) }}>{fx(r.discovery_lift)}</span>
    </div>
  );
  return (
    <Frame plain source="github.com/lyf28/data-mining-infidelity-analysis">
      <div style={{ position: 'absolute', left: PAD, top: 118, width: 960 }}>
        <div style={{ fontFamily: F.mono, fontSize: 24, color: C.ochre, letterSpacing: '0.1em' }}>資料探勘 · 期末專題報告</div>
        <h1 style={{ fontFamily: F.serif, fontWeight: 800, fontSize: 128, lineHeight: 1.12, margin: '34px 0 0', letterSpacing: '0.02em' }}>
          哪些條件<br />和外遇有關？
        </h1>
        <p style={{ fontSize: 32, lineHeight: 1.6, color: C.ink2, margin: '40px 0 0', width: 900 }}>
          用關聯規則、子群探勘、分群和分類模型，分析三份婚姻問卷裡 {int(total)} 位受訪者的回答。
        </p>
        <div style={{ marginTop: 56, borderTop: `2px solid ${C.ink}`, borderBottom: `2px solid ${C.ink}`, padding: '12px 0', width: 860 }}>
          {surveys.map((s) => (
            <div key={s.name} style={{ display: 'grid', gridTemplateColumns: '380px 230px 1fr', fontFamily: F.mono, fontSize: 22, lineHeight: 1.9 }}>
              <span>{s.name}</span>
              <span style={{ color: C.ink2 }}>n = {int(s.row.n)}</span>
              <span style={{ color: C.ink2 }}>外遇 {pct(s.row.rate)}</span>
            </div>
          ))}
        </div>
      </div>
      <div style={{ position: 'absolute', left: 1130, top: 132, width: 670 }}>
        <div style={{ fontFamily: F.mono, fontSize: 18, color: C.ink3, borderBottom: `1.5px solid ${C.ink}`, paddingBottom: 8, display: 'flex', justifyContent: 'space-between' }}>
          <span>C 的 {cRules.length} 條規則（探索組）</span>
          <span>lift</span>
        </div>
        <div style={{ paddingTop: 8 }}>
          {risk.map((r, i) => line(r, i, 1 - i * 0.07))}
          <div style={{ fontFamily: F.mono, fontSize: 18, color: C.ink3, lineHeight: 1.85, textAlign: 'center' }}>…… 另外 {cRules.length - risk.length - prot.length} 條 ……</div>
          {prot.map((r, i) => line(r, i, 0.6 + i * 0.08))}
        </div>
        <div style={{ borderTop: `1.5px solid ${C.ink}`, marginTop: 6, paddingTop: 8, fontSize: 18, color: C.ink3 }}>
          每行一條規則：{'{'}條件{'}'} ⇒ 外遇。lift = 符合條件者的外遇比例 ÷ 族群平均；紅 &gt; 1 風險，藍 &lt; 1 保護
        </div>
      </div>
    </Frame>
  );
};

// ---------------------------------------------------------------- summary

const Answers: Page = () => {
  const ms01 = rule('E-MS01');
  const fs01 = rule('E-FS01');
  const unhappy = data.models.odds_ratios.find((o) => o.column === 'marriage_happiness' && o.level === '不太快樂')!;
  const singles = data.e.contrast.singles.length;
  const same = singles - data.e.contrast.singles_significant;
  const fair = data.clusters.fair_1974.k_selection.find((k) => k.k === 4)!;
  const aer = data.clusters.aer_1969.k_selection.find((k) => k.k === 2)!;
  const mh = data.clusters.checks;
  const closer = mined.filter((r) => r.closer_to_1).length;
  const retained = median(mined.map((r) => num(r.retained)));
  const ciPass = data.checks.filter((c) => c.source !== 'tree').reduce((s, c) => s + c.holdout_ci_claimed_side, 0);
  const checked = data.checks.filter((c) => c.source !== 'tree').reduce((s, c) => s + c.rules, 0);
  const bg = data.models.auc.filter((a) => a.feature_set === 'background').map((a) => a.auc);
  const wd = data.models.auc.filter((a) => a.feature_set === 'with_divorce_attitude').map((a) => a.auc);
  const rows: { q: string; a: ReactNode; how: string }[] = [
    {
      q: '哪些條件和外遇有關？',
      a: <>婚姻「不太快樂」最強：驗證組已婚男性 lift <Mark><Mono>{fx(ms01.holdout_lift)}</Mono></Mark>、女性 <Mono>{fx(fs01.holdout_lift)}</Mono>；控制其他 12 個條件後勝算比 <Mono>{fx(unhappy.adjusted_or)}</Mono></>,
      how: '關聯規則 · 邏輯斯迴歸',
    },
    {
      q: '男女的模式一樣嗎？',
      a: <>男性回報較多（<Mono>{pct(data.gss.men.rate)}</Mono> 對 <Mono>{pct(data.gss.women.rate)}</Mono>），但 {singles} 個單一條件中 <Mark><Mono>{same}</Mono> 個</Mark>的作用男女沒有差別</>,
      how: '分性別 Apriori · 對比集探勘',
    },
    {
      q: '婚姻能分成幾種類型嗎？',
      a: <>分得出「人生階段」（輪廓係數 <Mono>{fx(fair.silhouette)}</Mono>／<Mono>{fx(aer.silhouette)}</Mono>），但同樣結婚年數下，新婚型勝算比 <Mono>{fx(mh[0]['Odds ratio within years-married groups'])}</Mono>／<Mono>{fx(mh[1]['Odds ratio within years-married groups'])}</Mono></>,
      how: 'K-Modes · LCA · Mantel-Haenszel',
    },
    {
      q: '規則換一批人還成立嗎？',
      a: <>{mined.length} 條探勘規則中 <Mark><Mono>{closer}</Mono> 條</Mark>的 lift 往 1 縮，中位數保留 <Mono>{pct(retained, 0)}</Mono>；{checked} 條中 <Mono>{ciPass}</Mono> 條驗證組 95% CI 在宣稱的一側</>,
      how: 'holdout · Wilson CI · BH-FDR',
    },
    {
      q: '能用這些條件預測個人嗎？',
      a: <>不太能：驗證組 AUC <Mono>{fx(Math.min(...bg))}–{fx(Math.max(...bg))}</Mono>；加上離婚與態度 <Mono>{fx(Math.min(...wd))}–{fx(Math.max(...wd))}</Mono></>,
      how: 'LR · 決策樹 · 隨機森林 · GBDT',
    },
  ];
  return (
    <Frame section="摘要" source="results/final · results/models · results/clustering">
      <Head kicker="摘要" title="五個問題，先看答案" />
      <Body>
        <div style={{ borderTop: `2.5px solid ${C.ink}`, borderBottom: `2.5px solid ${C.ink}` }}>
          {rows.map((r, i) => (
            <div key={r.q} style={{ display: 'grid', gridTemplateColumns: '70px 440px 1fr 300px', alignItems: 'center', minHeight: 132, borderTop: i ? `1px solid ${C.grid}` : undefined, columnGap: 24 }}>
              <span style={{ fontFamily: F.serif, fontSize: 48, fontWeight: 700, color: C.ochre }}>{i + 1}</span>
              <span style={{ fontFamily: F.serif, fontSize: 32, fontWeight: 700, lineHeight: 1.3 }}>{r.q}</span>
              <span style={{ fontSize: 26, lineHeight: 1.55 }}>{r.a}</span>
              <span style={{ fontFamily: F.mono, fontSize: 19, color: C.ink3, lineHeight: 1.5 }}>
                {r.how.split(' · ').map((t, j) => (
                  <span key={t}>{j ? ' · ' : ''}<span style={{ whiteSpace: 'nowrap' }}>{t}</span></span>
                ))}
              </span>
            </div>
          ))}
        </div>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- technique map

const MapPage: Page = () => {
  const total = (key: 'rules' | 'holdout_ci_claimed_side') => data.checks.filter((c) => c.source !== 'tree').reduce((sum, c) => sum + c[key], 0);
  const cFinal = data.c.funnel[data.c.funnel.length - 1]['Remaining Patterns'];
  const bestBackground = Math.max(...data.models.auc.filter((a) => a.feature_set === 'background').map((a) => a.auc));
  const outputs = [
    `探索 ${int(data.gss.discovery.n)} · 驗證 ${int(data.gss.holdout.n)} 人`,
    `${int(data.c.funnel[0]['Remaining Patterns'])} 個項目集 · ${int(data.e.funnel.candidates)} 條候選`,
    `C ${cFinal} 條 · E ${data.e.funnel.handover} 條規則`,
    `${total('rules')} 條中 ${total('holdout_ci_claimed_side')} 條 CI 在宣稱側`,
    `k = 4 / 2 · 最好 AUC ${fx(bestBackground)}`,
  ];
  const steps: { n: string; title: string; who: string; items: [string, string][] }[] = [
    {
      n: '1', title: '資料準備', who: 'A · D',
      items: [
        ['離散化成項目', `${data.gss.condition_columns} 欄 → ${data.gss.items} 個項目`],
        ['缺漏不補值', '空白 = 沒有該項目'],
        ['分層雜湊切分', `探索 70% · 驗證 30%`],
      ],
    },
    {
      n: '2', title: '樣式探勘', who: 'C · E',
      items: [
        ['Apriori / FP-Growth', 'min count 100 · 長度 ≤ 6'],
        ['Subgroup Discovery', 'beam 500 · WRAcc'],
        ['分性別 Apriori', '長度 ≤ 3 · 9,716 候選'],
        ['對比集探勘', 'log 比率比 z 檢定'],
      ],
    },
    {
      n: '3', title: '統計篩選', who: 'C · E',
      items: [
        ['Fisher 精確檢定', '單尾 / 雙尾'],
        ['BH-FDR', 'q < 0.05'],
        ['冗餘修剪', '改善 ≥ 0.02 / ≥ 2 pp'],
        ['多指標排序', 'lift · improvement · WRAcc'],
      ],
    },
    {
      n: '4', title: '驗證', who: 'D',
      items: [
        ['Holdout 重測', 'Wilson 95% CI · 二項檢定'],
        ['年代 · 沒離過婚 · 加權', 'Kish 有效樣本數'],
        ['CART 決策樹', '5-fold CV 選深度'],
        ['外部資料', '1969 · 1974 + Mantel-Haenszel'],
      ],
    },
    {
      n: '5', title: '分群與建模', who: 'D · E',
      items: [
        ['K-Modes', 'Hamming 距離 · 輪廓係數'],
        ['潛在類別分析 LCA', 'EM · BIC'],
        ['邏輯斯迴歸', '調整後勝算比'],
        ['LR · RF · GBDT', 'AUC + paired bootstrap'],
      ],
    },
  ];
  return (
    <Frame section="方法總覽" source="docs/*.md · results/*/report.md">
      <Head kicker="方法總覽" title="這份報告用到的資料探勘技巧" lede="每一步都有人負責、有參數，也都有可重跑的腳本；後面每一頁的左上角都標出它屬於哪一步。" />
      <Body top={BODY_LEDE + 20}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', columnGap: 34, height: '100%' }}>
          {steps.map((s, i) => (
            <div key={s.n} style={{ position: 'relative', borderTop: `2.5px solid ${C.ink}`, paddingTop: 16, display: 'flex', flexDirection: 'column' }}>
              <div style={{ fontFamily: F.serif, fontSize: 34, fontWeight: 700 }}>
                <span style={{ color: C.ochre, marginRight: 12 }}>{s.n}</span>{s.title}
              </div>
              <div style={{ fontFamily: F.mono, fontSize: 17, color: C.ink3, marginTop: 4 }}>負責 {s.who}</div>
              {i < steps.length - 1 && (
                <span style={{ position: 'absolute', right: -27, top: 20, fontSize: 24, color: C.ochre }}>→</span>
              )}
              <div style={{ marginTop: 10 }}>
                {s.items.map(([t, p]) => (
                  <div key={t} style={{ padding: '14px 0', borderTop: `1px solid ${C.grid}` }}>
                    <div style={{ fontSize: 25, fontWeight: 600, lineHeight: 1.35 }}>{t}</div>
                    <div style={{ fontFamily: F.mono, fontSize: 18, color: C.ink2, lineHeight: 1.5, marginTop: 4 }}>{p}</div>
                  </div>
                ))}
              </div>
              <div style={{ marginTop: 'auto', borderTop: `1.5px solid ${C.ink}`, paddingTop: 10 }}>
                <div style={{ fontSize: 17, color: C.ink3 }}>產出</div>
                <div style={{ fontFamily: F.mono, fontSize: 18, lineHeight: 1.45, marginTop: 2 }}>{outputs[i]}</div>
              </div>
            </div>
          ))}
        </div>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- §1 data

const DataPage: Page = () => {
  const row = (survey: string, sex: string) => data.surveys.find((s) => s.survey === survey && s.sex === sex);
  const rows = [
    { name: 'GSS 1991–2022', who: `結過婚的美國成人（${data.gss.years} 個年份）`, key: 'GSS 1991-2022', q: '婚後是否曾和配偶以外的人發生性關係（一生）' },
    { name: '1969 Psychology Today', who: '自願回覆的已婚男女', key: '1969 Psychology Today', q: '過去一年有沒有婚外性行為' },
    { name: '1974 Redbook', who: '自願回覆的已婚女性', key: '1974 Redbook', q: '花在外遇上的時間大於 0' },
  ];
  const cell = (r?: { rate: number }) => (r ? pct(r.rate) : '—');
  return (
    <Frame section="§1 資料與前處理" source="results/final/survey_overview.csv · docs/datasets.md">
      <Head kicker="§1 資料" title="三份問卷，三種「外遇」的問法" />
      <Body>
        <Table
          size={25}
          rowHeight={92}
          cols={[
            { label: '問卷', width: 300, render: (r) => <span style={{ fontWeight: 600 }}>{r.name}</span> },
            { label: '受訪者', width: 420, render: (r) => r.who },
            { label: '人數', width: 125, align: 'right', mono: true, render: (r) => int((r.key === '1974 Redbook' ? row(r.key, '女') : row(r.key, '全部'))!.n) },
            { label: '「外遇」怎麼問', width: 455, render: (r) => r.q },
            { label: '男', width: 120, align: 'right', mono: true, render: (r) => cell(row(r.key, '男')) },
            { label: '女', width: 120, align: 'right', mono: true, render: (r) => cell(row(r.key, '女')) },
            { label: '全部', width: 140, align: 'right', mono: true, render: (r) => <b>{cell(r.key === '1974 Redbook' ? row(r.key, '女') : row(r.key, '全部'))}</b> },
          ]}
          rows={rows}
        />
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', columnGap: 48, marginTop: 52 }}>
          <Side>
            <b style={{ color: C.ink }}>GSS 是主資料。</b>有 {data.gss.condition_columns} 個條件欄（性別、年齡、婚姻與生活快樂程度、宗教、小孩、收入……），但<b style={{ color: C.ink }}>沒有結婚年數</b>。
          </Side>
          <Side>
            <b style={{ color: C.ink }}>問法不同，比例不能跨問卷比。</b>我們只在同一份問卷內比較（lift），1969、1974 用來檢查 GSS 測不到的「結婚年數」。
          </Side>
          <Side>
            <b style={{ color: C.ink }}>類別不平衡。</b>GSS 只有 <Mono color={C.ink}>{pct(data.gss.all.rate)}</Mono> 回答有外遇，全猜「沒有」準確率就有 <Mono color={C.ink}>{pct(1 - data.gss.all.rate)}</Mono>，所以規則看 lift、模型看 AUC，不看準確率。
          </Side>
        </div>
      </Body>
    </Frame>
  );
};

const EncodingPage: Page = () => {
  const example: [string, string, string][] = [
    ['性別', '男', '性別=男'],
    ['年齡', '47', '年齡=40-49歲'],
    ['婚姻快樂程度', '很快樂', '婚姻=很快樂'],
    ['上教堂頻率', '一年幾次', '上教堂=偶爾去'],
    ['小孩數', '2', '小孩=1到2個'],
    ['收入', '中', '收入=中'],
    ['配偶同宗教？', '（空白）', '—'],
    ['外遇', '0', '目標，不是項目'],
  ];
  return (
    <Frame section="§1 資料與前處理" source="scripts/rule_tools.py · data/raw/gss_clean_full.csv">
      <Head kicker="§1 前處理 · 離散化與項目化" title="每位受訪者變成一筆「交易」" lede="關聯規則只吃「項目」：每個欄位的每個類別都是一個項目，一個人有哪些項目，就像一張購物明細。" />
      <Body top={BODY_LEDE}>
        <div style={{ display: 'grid', gridTemplateColumns: '660px 120px 1fr', alignItems: 'start' }}>
          <div>
            <div style={{ fontSize: 20, color: C.ink3, marginBottom: 8 }}>一位受訪者（示意，不是真實資料）</div>
            <Table
              size={23}
              rowHeight={46}
              cols={[
                { label: '欄位', width: 240, render: (r: [string, string, string]) => r[0] },
                { label: '原始回答', width: 170, render: (r) => r[1] },
                { label: '項目', width: 250, mono: true, render: (r) => <span style={{ color: r[2].includes('=') ? C.ink : C.ink3 }}>{r[2]}</span> },
              ]}
              rows={example}
            />
          </div>
          <div style={{ textAlign: 'center', fontSize: 56, color: C.ochre, paddingTop: 170 }}>→</div>
          <div style={{ paddingTop: 34 }}>
            <div style={{ fontSize: 20, color: C.ink3, marginBottom: 12 }}>變成一筆交易</div>
            <div style={{ fontFamily: F.mono, fontSize: 27, lineHeight: 1.75, background: C.paper2, padding: '22px 28px', borderLeft: `3px solid ${C.ink}` }}>
              {'{ '}性別=男, 年齡=40-49歲,<br />
              {'  '}婚姻=很快樂, 上教堂=偶爾去,<br />
              {'  '}小孩=1到2個, 收入=中 {'}'}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: 30, marginTop: 34 }}>
              {[
                [`${data.gss.condition_columns} → ${data.gss.items}`, '條件欄 → 項目'],
                ['不補值', '空白就是沒有這個項目'],
                ['5 組', '年齡（29 以下 … 60 以上）'],
                ['5 欄排除', 'id、年份、權重、外遇、年齡數值'],
              ].map(([big, small]) => (
                <div key={small} style={{ borderTop: `1px solid ${C.rule}`, padding: '12px 0' }}>
                  <div style={{ fontFamily: F.serif, fontSize: 34, fontWeight: 700 }}>{big}</div>
                  <div style={{ fontSize: 21, color: C.ink2 }}>{small}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const MissingPage: Page = () => {
  const label: Record<string, string> = { same_religion: '配偶是否同宗教', attitude: '對外遇的態度', marriage_happiness: '婚姻快樂程度', spouse_edu_gap: '配偶教育高低' };
  const x = lin(0, 0.65, 0, 330);
  const r = lin(0, 0.3, 0, 330);
  const gaps = data.gss.missing.map((m) => m.rate_missing - m.rate_present);
  const W = 1000;
  return (
    <Frame section="§1 資料與前處理" source="docs/data_quality.md · data/raw/gss_clean_full.csv">
      <Head kicker="§1 前處理 · 資料品質" title="四個欄位缺了三到六成，而且不是隨機缺" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 60 }}>
          <div>
            <svg width={W} height={530}>
              <text x={230} y={20} style={svgText(20, C.ink3, F.sans)}>空白比例（GSS {int(data.gss.all.n)} 人）</text>
              <text x={640} y={20} style={svgText(20, C.ink3, F.sans)}>外遇比例：空白者 vs 有填答者</text>
              {[0, 0.1, 0.2, 0.3].map((t) => (
                <g key={t}>
                  <line x1={640 + r(t)} x2={640 + r(t)} y1={40} y2={468} stroke={C.grid} />
                  <text x={640 + r(t)} y={494} textAnchor="middle" style={svgText(16, C.ink3)}>{t * 100}%</text>
                </g>
              ))}
              {data.gss.missing.map((m, i) => {
                const y = 66 + i * 108;
                return (
                  <g key={m.column}>
                    <text x={0} y={y + 24} style={svgText(25, C.ink, F.sans)}>{label[m.column]}</text>
                    <rect x={230} y={y} width={x(m.share)} height={34} fill={C.ink2} />
                    <text x={230 + x(m.share) + 12} y={y + 25} style={svgText(23, C.ink)}>{pct(m.share)}</text>
                    <text x={230} y={y + 62} style={svgText(17, C.ink3)}>{int(m.missing)} 人空白</text>
                    <line x1={640 + r(m.rate_present)} x2={640 + r(m.rate_missing)} y1={y + 17} y2={y + 17} stroke={C.ink3} strokeWidth={2} />
                    <circle cx={640 + r(m.rate_present)} cy={y + 17} r={8} fill={C.paper} stroke={C.ink} strokeWidth={2.5} />
                    <circle cx={640 + r(m.rate_missing)} cy={y + 17} r={9} fill={C.risk} />
                    <text x={640 + r(m.rate_missing) + 16} y={y + 24} style={svgText(20, C.ink)}>{pct(m.rate_missing)}</text>
                    <text x={640 + r(m.rate_present) - 14} y={y + 24} textAnchor="end" style={svgText(20, C.ink3)}>{pct(m.rate_present)}</text>
                  </g>
                );
              })}
              <circle cx={648} cy={522} r={7} fill={C.paper} stroke={C.ink} strokeWidth={2.5} />
              <text x={662} y={528} style={svgText(18, C.ink2, F.sans)}>有填答</text>
              <circle cx={758} cy={522} r={8} fill={C.risk} />
              <text x={772} y={528} style={svgText(18, C.ink2, F.sans)}>空白</text>
            </svg>
            <div style={{ fontSize: 21, color: C.ink3, marginTop: 10 }}>
              另外「收入＝無收入或未回答」有 {int(data.gss.no_answer_income)} 人：沒收入和不回答混在一起。
            </div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 30 }}>
            <Side>
              <b style={{ color: C.ink }}>四欄都是空白者外遇比例較高</b>，差 <Mono color={C.ink}>{fx(Math.min(...gaps) * 100, 1)}–{fx(Math.max(...gaps) * 100, 1)}</Mono> 個百分點：「缺」本身帶資訊，所以不補值，空白就是「沒有這個項目」。
            </Side>
            <Side>
              <b style={{ color: C.ink }}>婚姻快樂程度只問目前已婚者。</b>規則裡出現它，就等於偷偷加上「目前已婚」→ E 只在已婚者裡找規則。
            </Side>
            <Side>
              <b style={{ color: C.ink }}>「曾離婚」「外遇態度」可能是外遇的結果。</b>不能當原因看 → D 另外做「只看沒離過婚的人」。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const FACTOR_PANELS: { column: string; title: string; labels?: Record<string, string> }[] = [
  { column: 'marriage_happiness', title: '婚姻快樂程度（只問已婚者）' },
  { column: 'religiosity_3', title: '上教堂頻率', labels: { '高(幾乎每週去)': '幾乎每週', '中(偶爾去)': '偶爾', '低(幾乎不去教堂)': '幾乎不去' } },
  { column: 'ever_divorced', title: '是否曾離婚', labels: { 否: '沒有', 是: '有' } },
  { column: 'children_3', title: '小孩數' },
  { column: 'age_group', title: '年齡' },
  { column: 'life_happiness', title: '生活快樂程度' },
];

const EdaPage: Page = () => {
  const W = 520;
  const x = lin(0, 0.5, 150, W - 20);
  return (
    <Frame section="§1 資料與前處理" source="results/final/factors_by_sex.csv（點 = 比例，線 = Wilson 95% CI）">
      <Head kicker="§1 探索性分析 · 單一條件" title="單一條件：婚姻快樂程度的落差最大" />
      <Body>
        <div style={{ marginBottom: 6 }}>
          <Key color={C.ink} label="男性" />
          <Key color={C.ink} label="女性" hollow />
          <span style={{ fontSize: 21, color: C.ink3 }}>落差 = 同一性別內，最高和最低類別的外遇比例差（百分點）</span>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: `repeat(3, ${W}px)`, columnGap: 60, rowGap: 30 }}>
          {FACTOR_PANELS.map((p) => {
            const rows = data.factors.filter((f) => f.column === p.column);
            const cats = [...new Set(rows.map((r) => r.category))];
            const h = cats.length * 46 + 48;
            const gap = (sex: string) => {
              const v = rows.filter((r) => r.sex === sex).map((r) => r.rate);
              return fx((Math.max(...v) - Math.min(...v)) * 100, 0);
            };
            return (
              <div key={p.column}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', borderBottom: `1.5px solid ${C.ink}`, paddingBottom: 6 }}>
                  <span style={{ fontSize: 23, fontWeight: 600 }}>{p.title}</span>
                  <span style={{ fontFamily: F.mono, fontSize: 17, color: C.ink2 }}>落差 男 {gap('男')} · 女 {gap('女')} pp</span>
                </div>
                <svg width={W} height={h}>
                  {[0, 0.1, 0.2, 0.3, 0.4, 0.5].map((t) => (
                    <g key={t}>
                      <line x1={x(t)} x2={x(t)} y1={6} y2={h - 30} stroke={C.grid} />
                      <text x={x(t)} y={h - 8} textAnchor="middle" style={svgText(16, C.ink3)}>{t * 100}%</text>
                    </g>
                  ))}
                  {cats.map((cat, i) => {
                    const y = 28 + i * 46;
                    const m = rows.find((r) => r.category === cat && r.sex === '男')!;
                    const f = rows.find((r) => r.category === cat && r.sex === '女')!;
                    return (
                      <g key={cat}>
                        <text x={0} y={y + 7} style={svgText(20, C.ink, F.sans)}>{p.labels?.[cat] ?? cat}</text>
                        <line x1={x(m.rate_low)} x2={x(m.rate_high)} y1={y - 6} y2={y - 6} stroke={C.ink} strokeWidth={2} />
                        <circle cx={x(m.rate)} cy={y - 6} r={7} fill={C.ink} />
                        <line x1={x(f.rate_low)} x2={x(f.rate_high)} y1={y + 7} y2={y + 7} stroke={C.ink2} strokeWidth={2} />
                        <circle cx={x(f.rate)} cy={y + 7} r={6.5} fill={C.paper} stroke={C.ink} strokeWidth={2} />
                      </g>
                    );
                  })}
                </svg>
              </div>
            );
          })}
        </div>
      </Body>
    </Frame>
  );
};

const SplitPage: Page = () => {
  const d = data.gss.discovery;
  const h = data.gss.holdout;
  const total = d.n + h.n;
  const w = 1680;
  const years = data.gss.split_by_year;
  const maxGap = Math.max(...years.map((y) => Math.abs(y.discovery_rate - y.holdout_rate)));
  const cx = (i: number) => 90 + i * ((w - 130) / (years.length - 1));
  const cy = lin(0.13, 0.21, 170, 12);
  return (
    <Frame section="§1 資料與前處理" source="scripts/make_holdout_split.py · data/splits/gss_holdout_split.csv">
      <Head kicker="§1 驗證設計 · holdout" title="先把 30% 鎖起來，找規則的人看不到" />
      <Body>
        <div style={{ display: 'flex', fontFamily: F.mono }}>
          <div style={{ width: (w * d.n) / total, background: C.ink, color: C.paper, padding: '22px 26px' }}>
            <div style={{ fontSize: 22, opacity: 0.8 }}>探索組 discovery · 70%</div>
            <div style={{ fontSize: 46, fontWeight: 600, marginTop: 6 }}>{int(d.n)} 人</div>
            <div style={{ fontSize: 22, marginTop: 6 }}>外遇 {pct(d.rate, 2)} · C、E 只能用這組找規則</div>
          </div>
          <div style={{ width: (w * h.n) / total, border: `3px solid ${C.ink}`, borderLeft: 'none', padding: '19px 26px', backgroundImage: `repeating-linear-gradient(135deg, transparent 0 14px, ${C.paper2} 14px 22px)` }}>
            <div style={{ fontSize: 22, color: C.ink2 }}>驗證組 holdout · 30%</div>
            <div style={{ fontSize: 46, fontWeight: 600, marginTop: 6 }}>{int(h.n)} 人</div>
            <div style={{ fontSize: 22, marginTop: 6 }}>外遇 {pct(h.rate, 2)} · 只給 D 重測</div>
          </div>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', columnGap: 56, marginTop: 34 }}>
          <div>
            <div style={{ fontFamily: F.serif, fontSize: 28, fontWeight: 700, marginBottom: 8 }}>怎麼切</div>
            <div style={{ fontSize: 23, lineHeight: 1.6, color: C.ink2 }}>
              依「年份 × 性別 × 是否外遇」分成 <Mono color={C.ink}>{data.gss.strata}</Mono> 層，每層用 <Mono color={C.ink}>SHA-256(年份, id)</Mono> 排序取 30%：兩組外遇比例一樣，任何電腦都切得一模一樣。
            </div>
          </div>
          <div>
            <div style={{ fontFamily: F.serif, fontSize: 28, fontWeight: 700, marginBottom: 8 }}>為什麼要切</div>
            <div style={{ fontSize: 23, lineHeight: 1.6, color: C.ink2 }}>
              C 掃過 <Mono color={C.ink}>{int(data.c.funnel[0]['Remaining Patterns'])}</Mono> 個條件組合，E 檢定了 <Mono color={C.ink}>{int(data.e.funnel.candidates)}</Mono> 條候選。挑最強的，必然挑到「碰巧強」的。
            </div>
          </div>
          <div>
            <div style={{ fontFamily: F.serif, fontSize: 28, fontWeight: 700, marginBottom: 8 }}>怎麼用</div>
            <div style={{ fontSize: 23, lineHeight: 1.6, color: C.ink2 }}>
              規則在探索組定案、交接後，D 才在驗證組算 lift、信賴區間和 q 值。交接前 C、E 只能用 <span style={{ whiteSpace: 'nowrap' }}><Mono color={C.ink}>--check-only</Mono></span> 檢查格式。
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 28, marginTop: 34 }}>
          <span style={{ fontSize: 22, fontWeight: 600 }}>分層的效果：{years.length} 個年份，兩組的外遇比例</span>
          <Key color={C.ink} label="探索組" />
          <Key color={C.ink} label="驗證組" hollow />
          <span style={{ fontSize: 21, color: C.ink2 }}>最大差 <Mono color={C.ink}>{fx(maxGap * 100, 2)}</Mono> 個百分點</span>
        </div>
        <svg width={w} height={205}>
          {[0.14, 0.16, 0.18, 0.2].map((t) => (
            <g key={t}>
              <line x1={60} x2={w} y1={cy(t)} y2={cy(t)} stroke={C.grid} />
              <text x={0} y={cy(t) + 6} style={svgText(16, C.ink3)}>{pct(t, 0)}</text>
            </g>
          ))}
          {years.map((y, i) => (
            <g key={y.year}>
              <circle cx={cx(i)} cy={cy(y.holdout_rate)} r={10} fill="none" stroke={C.ink} strokeWidth={2} />
              <circle cx={cx(i)} cy={cy(y.discovery_rate)} r={5.5} fill={C.ink} />
              <text x={cx(i)} y={198} textAnchor="middle" style={svgText(16, C.ink3)}>{y.year}</text>
            </g>
          ))}
        </svg>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- §2 task C

const MetricsPage: Page = () => {
  const r = rule('C01');
  const line = (name: string, formula: ReactNode, value: ReactNode, result: string, strong = false) => (
    <div style={{ display: 'grid', gridTemplateColumns: '200px 300px 250px 1fr', alignItems: 'baseline', padding: '15px 0', borderTop: `1px solid ${C.grid}` }}>
      <span style={{ fontFamily: F.serif, fontSize: 32, fontWeight: 700 }}>{name}</span>
      <span style={{ fontFamily: F.mono, fontSize: 21, color: C.ink2 }}>{formula}</span>
      <span style={{ fontFamily: F.mono, fontSize: 21 }}>{value}</span>
      <span style={{ fontFamily: F.mono, fontSize: 32, fontWeight: 600, textAlign: 'right', color: strong ? C.risk : C.ink }}>{strong ? <Mark>{result}</Mark> : result}</span>
    </div>
  );
  // The 2 x 2 table behind every metric and behind Fisher's exact test.
  const N = r.discovery_population_n;
  const a = r.discovery_affairs;
  const b = r.discovery_n - a;
  const c = r.discovery_population_affairs - a;
  const d = N - a - b - c;
  const cell = (v: number, strong = false) => (
    <div style={{ fontFamily: F.mono, fontSize: 26, textAlign: 'right', padding: '12px 16px', background: strong ? C.mark : undefined, fontWeight: strong ? 600 : 400 }}>{int(v)}</div>
  );
  const head = (t: ReactNode) => <div style={{ fontSize: 19, color: C.ink2, textAlign: 'right', padding: '8px 16px' }}>{t}</div>;
  return (
    <Frame section="§2 關聯規則（C）" source="results/final/rule_metrics.csv（C01，探索組）">
      <Head kicker="§2 關聯規則 · 評估指標" title="support、confidence、lift：用一條規則算一次" />
      <Body>
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 28, marginBottom: 18 }}>
          <span style={{ fontFamily: F.mono, fontSize: 22, color: C.ochre }}>C01</span>
          <RuleText text={r.antecedent} size={34} />
          <span style={{ fontSize: 24, color: C.ink2 }}>族群：目前已婚（探索組 {int(r.discovery_population_n)} 人）</span>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1040px 1fr', columnGap: 60, alignItems: 'start' }}>
          <div style={{ borderBottom: `2.5px solid ${C.ink}`, borderTop: `2.5px solid ${C.ink}` }}>
            {line('coverage', '|X| ÷ N', `${int(r.discovery_n)} ÷ ${int(N)}`, pct(r.discovery_coverage, 2))}
            {line('support', '|X ∧ 外遇| ÷ N', `${int(a)} ÷ ${int(N)}`, pct(r.discovery_support, 2))}
            {line('confidence', '|X ∧ 外遇| ÷ |X|', `${int(a)} ÷ ${int(r.discovery_n)}`, pct(r.discovery_confidence))}
            {line('lift', 'confidence ÷ P(外遇)', `${pct(r.discovery_confidence)} ÷ ${pct(r.discovery_base_rate)}`, fx(r.discovery_lift), true)}
          </div>
          <div>
            <div style={{ fontSize: 20, color: C.ink3, marginBottom: 6 }}>同一張 2 × 2 表（探索組已婚者）</div>
            <div style={{ display: 'grid', gridTemplateColumns: '150px 1fr 1fr 1fr', borderTop: `2.5px solid ${C.ink}`, borderBottom: `2.5px solid ${C.ink}` }}>
              {head('')}{head('外遇')}{head('沒外遇')}{head('合計')}
              <div style={{ fontSize: 22, padding: '12px 0', borderTop: `1px solid ${C.ink2}` }}>符合 X</div>
              <div style={{ borderTop: `1px solid ${C.ink2}` }}>{cell(a, true)}</div>
              <div style={{ borderTop: `1px solid ${C.ink2}` }}>{cell(b)}</div>
              <div style={{ borderTop: `1px solid ${C.ink2}`, color: C.ink2 }}>{cell(a + b)}</div>
              <div style={{ fontSize: 22, padding: '12px 0', borderTop: `1px solid ${C.grid}` }}>不符合</div>
              <div style={{ borderTop: `1px solid ${C.grid}` }}>{cell(c)}</div>
              <div style={{ borderTop: `1px solid ${C.grid}` }}>{cell(d)}</div>
              <div style={{ borderTop: `1px solid ${C.grid}`, color: C.ink2 }}>{cell(c + d)}</div>
              <div style={{ fontSize: 22, padding: '12px 0', borderTop: `1px solid ${C.grid}`, color: C.ink2 }}>合計</div>
              <div style={{ borderTop: `1px solid ${C.grid}`, color: C.ink2 }}>{cell(a + c)}</div>
              <div style={{ borderTop: `1px solid ${C.grid}`, color: C.ink2 }}>{cell(b + d)}</div>
              <div style={{ borderTop: `1px solid ${C.grid}`, color: C.ink2 }}>{cell(N)}</div>
            </div>
            <div style={{ fontSize: 20, color: C.ink2, lineHeight: 1.55, marginTop: 12 }}>
              四個指標都只用這 4 格；C 的 Fisher 精確檢定也是對這張表算 p 值，再用 BH 校正。
            </div>
          </div>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: 64, marginTop: 40 }}>
          <Side>
            <b style={{ color: C.ink }}>lift &gt; 1 是風險規則，&lt; 1 是保護規則。</b>lift 是倍數：這群人的外遇比例是已婚者平均的 {fx(r.discovery_lift)} 倍。
          </Side>
          <Side>
            <b style={{ color: C.ink }}>只有 {int(r.discovery_n)} 人，所以要重測。</b>驗證組 {r.holdout_n} 人中 {r.holdout_affairs} 人外遇（{pct(r.holdout_confidence)}），lift <Mono color={C.ink}>{fx(r.holdout_lift)} {ci(r.holdout_lift_low, r.holdout_lift_high)}</Mono>。
          </Side>
        </div>
      </Body>
    </Frame>
  );
};

const AprioriPage: Page = () => {
  const settings = data.c.settings;
  const value = (name: string) => settings.find((s) => s.Parameter === name)!.Value;
  const minSupport = value('Minimum sample count') / data.c.datasets[0]['Discovery Samples'];
  const runs = data.c.mining.filter((m) => m.Algorithm !== 'Subgroup Discovery');
  const time = (ds: string, alg: string) => runs.find((m) => m.Dataset === ds && m.Algorithm === alg)!['Mining Time (s)'];
  const x = lin(0, 32, 0, 400);
  const params: [string, string][] = [
    ['實作', 'mlxtend apriori / fpgrowth'],
    ['最少涵蓋人數', `${value('Minimum sample count')} 人（support ≥ ${pct(minSupport, 2)}）`],
    ['規則長度', `${value('Minimum rule length')}–${value('Maximum rule length')} 個條件`],
    ['風險 / 保護門檻', `lift ≥ ${value('Minimum risk lift')} / ≤ ${value('Maximum protective lift')}`],
    ['顯著性', `Fisher 雙尾 + BH，q < ${value('FDR threshold')}`],
    ['最小改善量', `${value('Minimum improvement')}（加條件要更好）`],
    ['資料', `完整版 ${int(data.c.datasets[0]['Discovery Samples'])} · 男女平衡版 ${int(data.c.datasets[1]['Discovery Samples'])}`],
  ];
  return (
    <Frame section="§2 關聯規則（C）" source="results/overall_patterns/report.md（單次計時）">
      <Head kicker="§2 關聯規則 · 頻繁項目集" title={`Apriori 與 FP-Growth：同樣的 ${int(runs[0].Patterns)} 個項目集`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: '760px 1fr', columnGap: 80, alignItems: 'start' }}>
          <Table
            size={23}
            rowHeight={58}
            cols={[
              { label: 'C 的參數', width: 250, render: (r: [string, string]) => r[0] },
              { label: '設定', width: 510, mono: true, render: (r) => r[1] },
            ]}
            rows={params}
          />
          <div>
            <div style={{ fontSize: 21, color: C.ink3, marginBottom: 10 }}>挖掘時間（秒）</div>
            <svg width={840} height={250}>
              {['Full', 'Balanced'].map((ds, i) => {
                const y = 10 + i * 120;
                return (
                  <g key={ds}>
                    <text x={0} y={y + 20} style={svgText(22, C.ink, F.sans)}>{ds === 'Full' ? '完整版' : '平衡版'}</text>
                    <text x={0} y={y + 48} style={svgText(17, C.ink3)}>{int(runs.find((m) => m.Dataset === ds)!.Patterns)} 個</text>
                    {['Apriori', 'FP-Growth'].map((alg, j) => (
                      <g key={alg}>
                        <rect x={170} y={y + j * 44} width={x(time(ds, alg))} height={32} fill={alg === 'Apriori' ? C.ink3 : C.ink} />
                        <text x={180 + x(time(ds, alg))} y={y + j * 44 + 24} style={svgText(21, C.ink)}>{alg} {time(ds, alg).toFixed(2)}</text>
                      </g>
                    ))}
                  </g>
                );
              })}
            </svg>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 18, marginTop: 14 }}>
              <Side>
                <b style={{ color: C.ink }}>Apriori</b>：逐層產生候選，每層掃一次資料；子集不頻繁就剪掉（向下封閉性）。
              </Side>
              <Side>
                <b style={{ color: C.ink }}>FP-Growth</b>：把資料壓成 FP-tree，遞迴挖條件樹、不產生候選 → 完整版快 <Mono color={C.ink}>{fx(time('Full', 'Apriori') / time('Full', 'FP-Growth'), 1)}</Mono> 倍。
              </Side>
            </div>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const SubgroupPage: Page = () => {
  const ids = ['C01', 'C29', 'C26', 'C46'];
  const rows = ids.map((id) => rule(id));
  const sub = Object.entries(data.c.selection).filter(([, v]) => v.includes('subgroup')).map(([k]) => k);
  const byWracc = new Set(Object.entries(data.c.selection).filter(([, v]) => v.includes('wracc')).map(([k]) => k));
  const sd = data.c.mining.find((m) => m.Dataset === 'Full' && m.Algorithm === 'Subgroup Discovery')!;
  const cRules = data.rules.filter((r) => r.source === 'C');
  const medianCoverage = (picked: boolean) => median(cRules.filter((r) => byWracc.has(r.rule_id) === picked).map((r) => r.discovery_n));
  const W = 640;
  const H = 400;
  const x = log(0.004, 0.3, 64, W - 12);
  const y = log(0.04, 5, H - 46, 10);
  return (
    <Frame section="§2 關聯規則（C）" source="results/final/rule_metrics.csv · results/overall_patterns/report.md · rules/C_overall.csv（selection）">
      <Head kicker="§2 子群探勘 · Subgroup Discovery" title="lift 偏愛小群體，WRAcc 把群體大小算進去" />
      <Body>
        <div style={{ fontFamily: F.mono, fontSize: 28, background: C.paper2, padding: '16px 26px', borderLeft: `3px solid ${C.ink}`, display: 'inline-block' }}>
          WRAcc(X) = coverage(X) × ( confidence(X) − P(外遇) )
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: `1000px ${W}px`, columnGap: 40, marginTop: 26, alignItems: 'start' }}>
          <div>
            <Table
              size={21}
              rowHeight={58}
              cols={[
                { label: '規則', width: 400, render: (r: Rule) => <><Mono size={17} color={C.ochre}>{r.rule_id} </Mono><RuleText text={r.antecedent} size={18} arrow={false} /></> },
                { label: '探索 n', width: 100, align: 'right', mono: true, render: (r) => int(r.discovery_n) },
                { label: 'coverage', width: 120, align: 'right', mono: true, render: (r) => pct(r.discovery_coverage, 1) },
                { label: 'lift', width: 95, align: 'right', mono: true, render: (r) => <span style={{ color: dirColor(r.direction) }}>{fx(r.discovery_lift)}</span> },
                { label: 'WRAcc', width: 145, align: 'right', mono: true, render: (r) => fx(r.wracc, 4).replace('-', '−') },
                { label: '驗證 lift', width: 140, align: 'right', mono: true, render: (r) => fx(r.holdout_lift) },
              ]}
              rows={rows}
            />
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: 36, marginTop: 30 }}>
              <Side>
                依 lift 排，C01、C29 在最前面；依 <b style={{ color: C.ink }}>|WRAcc|</b> 排，反而是 C26、C46 這種上千人的群體。
              </Side>
              <Side>
                Beam search 寬度 500，每個方向留 200 個 → {sd.Patterns} 個子群（{sd['Mining Time (s)'].toFixed(1)} 秒）；47 條裡 <Mono color={C.ink}>{sub.length}</Mono> 條來自子群排序。
              </Side>
            </div>
          </div>
          <div>
            <div style={{ fontSize: 20, color: C.ink3, marginBottom: 4 }}>C 的 {cRules.length} 條規則：涵蓋率 vs lift（探索組，對數）</div>
            <svg width={W} height={H}>
              {[0.005, 0.01, 0.02, 0.05, 0.1, 0.2].map((t) => (
                <g key={t}>
                  <line x1={x(t)} x2={x(t)} y1={10} y2={H - 46} stroke={C.grid} />
                  <text x={x(t)} y={H - 24} textAnchor="middle" style={svgText(15, C.ink3)}>{pct(t, t < 0.01 ? 1 : 0)}</text>
                </g>
              ))}
              {[0.05, 0.1, 0.25, 0.5, 1, 2, 4].map((t) => (
                <g key={t}>
                  <line x1={64} x2={W - 12} y1={y(t)} y2={y(t)} stroke={t === 1 ? C.ink3 : C.grid} />
                  <text x={56} y={y(t) + 5} textAnchor="end" style={svgText(15, C.ink3)}>{t}</text>
                </g>
              ))}
              <text x={(W + 64) / 2} y={H - 2} textAnchor="middle" style={svgText(16, C.ink2, F.sans)}>coverage（族群中符合條件的比例）</text>
              {cRules.map((r) => (
                <g key={r.rule_id}>
                  {byWracc.has(r.rule_id) && <circle cx={x(r.discovery_coverage)} cy={y(r.discovery_lift)} r={11} fill="none" stroke={C.ink} strokeWidth={1.8} />}
                  <circle cx={x(r.discovery_coverage)} cy={y(r.discovery_lift)} r={5.5} fill={dirColor(r.direction)} />
                </g>
              ))}
            </svg>
            <div style={{ fontSize: 19, color: C.ink2, lineHeight: 1.5 }}>
              <svg width={24} height={16} style={{ display: 'inline-block', verticalAlign: 'middle' }}><circle cx={12} cy={8} r={7} fill="none" stroke={C.ink} strokeWidth={1.8} /></svg>
              {' '}依 WRAcc 選進的 {byWracc.size} 條：探索 n 中位數 <Mono color={C.ink}>{int(medianCoverage(true))}</Mono>；其他 {cRules.length - byWracc.size} 條 <Mono color={C.ink}>{int(medianCoverage(false))}</Mono>。
            </div>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const FUNNEL_ZH: Record<string, [string, string]> = {
  'Frequent itemsets (Full)': ['頻繁項目集', 'Apriori / FP-Growth，≥ 100 人'],
  'Lift filtering': ['lift 門檻', '≥ 1.5 或 ≤ 0.7'],
  'FDR filtering': ['Fisher 檢定 + BH-FDR', 'q < 0.05'],
  'Redundancy pruning': ['冗餘修剪', '多加條件至少改善 0.02'],
  'Cross-dataset stability': ['跨資料集穩定', '完整版與男女平衡版都出現'],
  'Ambiguity filtering': ['排除模糊標籤', '如「無收入或未回答」'],
  'Final shortlist': ['多指標排序', 'lift、improvement、WRAcc'],
  'Population review': ['人工檢查族群', '修正比較對象'],
};

const FunnelPage: Page = () => {
  const rows = data.c.funnel;
  const x = log(10, 200000, 0, 840);
  return (
    <Frame section="§2 關聯規則（C）" source="results/overall_patterns/report.md（Benjamini–Yekutieli 另做敏感度分析）">
      <Head kicker="§2 規則篩選" title={`從 ${int(rows[0]['Remaining Patterns'])} 個樣式到 ${rows[rows.length - 1]['Remaining Patterns']} 條規則`} />
      <Body>
        <svg width={1680} height={680}>
          {[10, 100, 1000, 10000, 100000].map((t) => (
            <g key={t}>
              <line x1={600 + x(t)} x2={600 + x(t)} y1={0} y2={640} stroke={C.grid} />
              <text x={600 + x(t)} y={668} textAnchor="middle" style={svgText(17, C.ink3)}>{int(t)}</text>
            </g>
          ))}
          {rows.map((r, i) => {
            const y = 12 + i * 79;
            const [name, how] = FUNNEL_ZH[r.Stage] ?? [r.Stage, ''];
            const prev = i ? rows[i - 1]['Remaining Patterns'] : null;
            return (
              <g key={r.Stage}>
                <text x={0} y={y + 26} style={svgText(26, C.ink, F.sans)}>{i + 1}. {name}</text>
                <text x={36} y={y + 56} style={svgText(18, C.ink3)}>{how}</text>
                <rect x={600} y={y + 6} width={x(r['Remaining Patterns'])} height={46} fill={i === rows.length - 1 ? C.risk : C.ink} opacity={i === rows.length - 1 ? 1 : 0.85 - i * 0.07} />
                <text x={612 + x(r['Remaining Patterns'])} y={y + 38} style={svgText(26, C.ink)}>{int(r['Remaining Patterns'])}</text>
                {prev && (
                  <text x={1680} y={y + 38} textAnchor="end" style={svgText(19, C.ink3)}>−{pct(1 - r['Remaining Patterns'] / prev, 0)}</text>
                )}
              </g>
            );
          })}
        </svg>
      </Body>
    </Frame>
  );
};

/** Table of C rules with discovery metrics and a dumbbell of discovery → holdout lift. */
const RuleTable = ({ ids, domain }: { ids: string[]; domain: [number, number] }) => {
  const W = 330;
  const x = log(domain[0], domain[1], 14, W - 14);
  const ticks = LIFT_TICKS.filter((t) => t >= domain[0] && t <= domain[1]);
  return (
    <Table
      size={21}
      rowHeight={56}
      cols={[
        { label: '規則', width: 590, render: (r: Rule) => <><Mono size={17} color={C.ochre}>{r.rule_id} </Mono><RuleText text={r.antecedent} size={18} arrow={false} wrap />{r.population && <Mono size={15} color={C.ink3}> 已婚者</Mono>}</> },
        { label: '探索 n', width: 100, align: 'right', mono: true, render: (r) => int(r.discovery_n) },
        { label: 'support', width: 110, align: 'right', mono: true, render: (r) => pct(r.discovery_support, 2) },
        { label: 'confidence', width: 130, align: 'right', mono: true, render: (r) => pct(r.discovery_confidence) },
        { label: 'lift', width: 90, align: 'right', mono: true, render: (r) => fx(r.discovery_lift) },
        {
          label: (
            <svg width={W} height={26}>
              {ticks.map((t) => <text key={t} x={x(t)} y={18} textAnchor="middle" style={svgText(15, C.ink3)}>{t}</text>)}
            </svg>
          ),
          width: W + 16,
          render: (r) => (
            <svg width={W} height={40}>
              <line x1={x(1)} x2={x(1)} y1={0} y2={40} stroke={C.ink3} strokeWidth={1} />
              <Dumbbell x={x} y={20} from={r.discovery_lift} to={r.holdout_lift} lo={Math.max(r.holdout_lift_low, domain[0])} hi={Math.min(r.holdout_lift_high, domain[1])} color={dirColor(r.direction)} />
            </svg>
          ),
        },
        { label: '驗證 lift [95% CI]', width: 260, align: 'right', mono: true, render: (r) => <><b>{fx(r.holdout_lift)}</b> <span style={{ color: C.ink3, fontSize: 17 }}>{ci(r.holdout_lift_low, r.holdout_lift_high)}</span></> },
      ]}
      rows={ids.map(rule)}
    />
  );
};

const RISK_IDS = ['C01', 'C02', 'C03', 'C04', 'C05', 'C06', 'C07', 'C08', 'C13', 'C23'];

const RiskRulesPage: Page = () => {
  const rs = RISK_IDS.map(rule);
  const span = (f: (r: Rule) => number) => `${fx(Math.min(...rs.map(f)))}–${fx(Math.max(...rs.map(f)))}`;
  return (
  <Frame section="§2 關聯規則（C）" source="results/final/rule_metrics.csv（○ 探索組 lift，● 驗證組 lift，色帶 = 95% CI）">
    <Head kicker="§2 C 的規則 · 風險" title={`風險規則：探索組 lift ${span((r) => r.discovery_lift)}，驗證組 ${span((r) => r.holdout_lift)}`} />
    <Body>
      <RuleTable ids={RISK_IDS} domain={[0.7, 5]} />
      <div style={{ fontSize: 22, color: C.ink2, marginTop: 18 }}>
        前 8 條是探索組 lift 最高的；C13、C23 涵蓋較多人（{int(rule('C13').discovery_n)}、{int(rule('C23').discovery_n)} 人），驗證組沒有縮水（{fx(rule('C13').discovery_lift)} → {fx(rule('C13').holdout_lift)}、{fx(rule('C23').discovery_lift)} → {fx(rule('C23').holdout_lift)}）。
      </div>
    </Body>
  </Frame>
  );
};

const ProtectiveRulesPage: Page = () => {
  const small = ['C28', 'C29', 'C30', 'C33'].map(rule);
  const large = ['C41', 'C42', 'C44', 'C46'].map(rule);
  const range = (rs: Rule[], f: (r: Rule) => number, show: (v: number) => string) =>
    `${show(Math.min(...rs.map(f)))}–${show(Math.max(...rs.map(f)))}`;
  return (
    <Frame section="§2 關聯規則（C）" source="results/final/rule_metrics.csv（○ 探索組 lift，● 驗證組 lift，色帶 = 95% CI）">
      <Head kicker="§2 C 的規則 · 保護" title={`保護規則：${range(small, (r) => r.discovery_n, int)} 人的往 1 靠，上千人的幾乎不變`} />
      <Body>
        <RuleTable ids={[...small, ...large].map((r) => r.rule_id)} domain={[0.04, 1.6]} />
        <div style={{ fontSize: 22, color: C.ink2, marginTop: 18, lineHeight: 1.6 }}>
          上面 4 條各只有 <Mono color={C.ink}>{range(small, (r) => r.discovery_n, int)}</Mono> 人，lift 從 <Mono color={C.ink}>{range(small, (r) => r.discovery_lift, fx)}</Mono> 變成 <Mono color={C.ink}>{range(small, (r) => r.holdout_lift, fx)}</Mono>；
          下面 4 條各有 <Mono color={C.ink}>{range(large, (r) => r.discovery_n, int)}</Mono> 人，lift <Mono color={C.ink}>{range(large, (r) => r.discovery_lift, fx)}</Mono> → <Mono color={C.ink}>{range(large, (r) => r.holdout_lift, fx)}</Mono>。
        </div>
      </Body>
    </Frame>
  );
};

const SexInRulesPage: Page = () => {
  const rows = data.within_sex.filter((r) => r.sex === '男');
  const y = lin(1, 3.6, 560, 20);
  const xs = [340, 940];
  const riskRules = data.rules.filter((r) => r.source === 'C' && r.direction === 'risk');
  const stillStrong = rows.filter((r) => r.same_sex_lift >= 1.2).length;
  const label = new Set(['C01', 'C09', 'C18', 'C26']);
  return (
    <Frame section="§2 關聯規則（C）" source="results/final/c_rules_within_sex.csv（驗證組）">
      <Head kicker="§2 C 的規則 · 檢查比較基準" title={`${rows.length} 條風險規則含「男性」：改和男性自己比`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: '1180px 1fr', columnGap: 50 }}>
          <svg width={1180} height={640}>
            {[1, 1.5, 2, 2.5, 3, 3.5].map((t) => (
              <g key={t}>
                <line x1={60} x2={1020} y1={y(t)} y2={y(t)} stroke={t === 1 ? C.ink3 : C.grid} />
                <text x={0} y={y(t) + 6} style={svgText(17, C.ink3)}>{t}</text>
              </g>
            ))}
            <line x1={60} x2={1020} y1={y(1.2)} y2={y(1.2)} stroke={C.ochre} strokeDasharray="6 5" />
            <text x={1028} y={y(1.2) + 6} style={svgText(17, C.ochre)}>1.2</text>
            <text x={xs[0]} y={600} textAnchor="middle" style={svgText(22, C.ink, F.sans)}>和全體比</text>
            <text x={xs[1]} y={600} textAnchor="middle" style={svgText(22, C.ink, F.sans)}>只和男性比</text>
            {rows.map((r) => (
              <g key={r.rule_id}>
                <line x1={xs[0]} x2={xs[1]} y1={y(r.holdout_lift)} y2={y(r.same_sex_lift)} stroke={label.has(r.rule_id) ? C.risk : C.riskSoft} strokeWidth={label.has(r.rule_id) ? 2.5 : 1.5} />
                <circle cx={xs[0]} cy={y(r.holdout_lift)} r={6} fill={C.risk} />
                <circle cx={xs[1]} cy={y(r.same_sex_lift)} r={6} fill={C.risk} />
                {label.has(r.rule_id) && (
                  <>
                    <text x={xs[0] - 16} y={y(r.holdout_lift) + 6} textAnchor="end" style={svgText(18, C.ink)}>{r.rule_id} {fx(r.holdout_lift)}</text>
                    <text x={xs[1] + 16} y={y(r.same_sex_lift) + 6} style={svgText(18, C.ink)}>{fx(r.same_sex_lift)}</text>
                  </>
                )}
              </g>
            ))}
          </svg>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 26, paddingTop: 10 }}>
            <Side>
              C 的 {riskRules.length} 條風險規則中 {rows.length} 條要求「男性」，lift 卻是和男女全體比：男性本身就是 <Mono color={C.ink}>{fx(rule('P1').holdout_lift)}</Mono> 倍。
            </Side>
            <Side>
              改成只和男性比，驗證組 lift 從 <Mono color={C.ink}>{fx(Math.min(...rows.map((r) => r.holdout_lift)))}–{fx(Math.max(...rows.map((r) => r.holdout_lift)))}</Mono> 變成 <Mono color={C.ink}>{fx(Math.min(...rows.map((r) => r.same_sex_lift)))}–{fx(Math.max(...rows.map((r) => r.same_sex_lift)))}</Mono>；<Mark>{stillStrong} 條仍 ≥ 1.2</Mark>。
            </Side>
            <Side>教訓：lift 的大小取決於「跟誰比」。E 直接在同性別內找規則，就沒有這個問題。</Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- §3 task E

const ESetupPage: Page = () => {
  const f = data.e.funnel;
  const s = data.e.settings;
  const steps: [string, string, number][] = [
    ['候選規則', `Apriori，≤ ${s.max_len} 個條件，≥ ${s.min_count} 人`, f.candidates],
    ['顯著', `單尾 Fisher + BH（${int(f.candidates)} 次檢定）q < ${s.alpha}`, f.significant],
    ['夠強', `lift ≥ ${s.min_lift} 或 ≤ ${fx(1 / num(s.min_lift))}`, f.strong],
    ['productive', `每加一個條件至少再差 ${s.min_gain} 個百分點`, f.productive],
    ['讀得懂', `≤ ${s.handover_max_len} 個條件、沒有模糊標籤`, f.readable],
    ['交接給 D', '最強 8 · 加乘 8 · 男女不同 3', f.handover],
  ];
  const x = log(10, 12000, 0, 520);
  const pops = data.e.populations;
  return (
    <Frame section="§3 男女分開的規則（E）" source="results/rules_by_sex/candidate_rules.csv · docs/rules_by_sex.md">
      <Head kicker="§3 分性別 Apriori · E" title={`男女分開找規則：${int(f.candidates)} 條候選留下 ${f.handover} 條`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: '520px 1fr', columnGap: 70 }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 26 }}>
            {(['男', '女'] as const).map((sex) => (
              <div key={sex} style={{ borderTop: `2.5px solid ${C.ink}`, paddingTop: 12 }}>
                <div style={{ fontSize: 22, color: C.ink2 }}>{sex === '男' ? '目前已婚男性' : '目前已婚女性'}（探索組）</div>
                <div style={{ fontFamily: F.serif, fontSize: 46, fontWeight: 700 }}>
                  {int(pops[sex].n)} 人 <span style={{ fontSize: 30, color: C.ink2 }}>外遇 {pct(pops[sex].rate)}</span>
                </div>
              </div>
            ))}
            <Side>
              只用已婚者：婚姻快樂、配偶宗教、配偶教育只有已婚者才有。13 個條件欄；「曾離婚」「外遇態度」刻意不用。
            </Side>
          </div>
          <svg width={1090} height={600}>
            {steps.map(([name, how, n], i) => {
              const y = 6 + i * 98;
              return (
                <g key={name}>
                  <text x={0} y={y + 28} style={svgText(26, C.ink, F.sans)}>{name}</text>
                  <text x={0} y={y + 58} style={svgText(17, C.ink3)}>{how}</text>
                  <rect x={480} y={y + 6} width={x(n)} height={42} fill={i === steps.length - 1 ? C.risk : C.ink} opacity={i === steps.length - 1 ? 1 : 0.85 - i * 0.08} />
                  <text x={492 + x(n)} y={y + 37} style={svgText(26, C.ink)}>{int(n)}</text>
                </g>
              );
            })}
          </svg>
        </div>
      </Body>
    </Frame>
  );
};

const VolcanoPage: Page = () => {
  const W = 1180;
  const H = 610;
  const x = log(0.03, 6, 70, W - 20);
  const yMax = 14;
  const y = lin(0, yMax, H - 50, 10);
  const minLift = num(data.e.settings.min_lift);
  const rows = candidates.rows;
  const selected = data.e.selected;
  const color = (risk: number, sig: boolean, productive: boolean) => {
    if (!sig) return C.rule;
    if (!productive) return risk ? C.riskSoft : C.protectSoft;
    return risk ? C.risk : C.protect;
  };
  const yv = (q: number) => Math.min(-Math.log10(Math.max(q, 1e-300)), yMax);
  const xv = (lift: number) => Math.max(lift, 0.032); // one candidate has lift 0: drawn at the left edge
  const f = data.e.funnel;
  return (
    <Frame section="§3 男女分開的規則（E）" source="results/rules_by_sex/candidate_rules.csv（每點一條候選規則）">
      <Head kicker="§3 候選規則的全貌 · volcano plot" title={`${int(rows.length)} 條候選：顯著的不少，真正有用的很少`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 50 }}>
          <svg width={W} height={H + 10}>
            {[0.05, 0.1, 0.25, 0.5, 1, 2, 4].map((t) => (
              <g key={t}>
                <line x1={x(t)} x2={x(t)} y1={10} y2={H - 50} stroke={t === 1 ? C.ink3 : C.grid} />
                <text x={x(t)} y={H - 24} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
              </g>
            ))}
            {[0, 2, 4, 6, 8, 10, 12, 14].map((t) => (
              <text key={t} x={56} y={y(t) + 6} textAnchor="end" style={svgText(17, C.ink3)}>{t === yMax ? `≥${t}` : t}</text>
            ))}
            <line x1={70} x2={W - 20} y1={y(-Math.log10(0.05))} y2={y(-Math.log10(0.05))} stroke={C.ochre} strokeDasharray="6 5" />
            <line x1={x(minLift)} x2={x(minLift)} y1={10} y2={H - 50} stroke={C.ochre} strokeDasharray="6 5" />
            <line x1={x(1 / minLift)} x2={x(1 / minLift)} y1={10} y2={H - 50} stroke={C.ochre} strokeDasharray="6 5" />
            {rows.filter((r) => !(r[1] < 0.05 && r[4])).map((r, i) => (
              <circle key={`a${i}`} cx={x(xv(r[0]))} cy={y(yv(r[1]))} r={2.6} fill={color(r[2], r[1] < 0.05, false)} fillOpacity={0.7} />
            ))}
            {rows.filter((r) => r[1] < 0.05 && r[4]).map((r, i) => (
              <circle key={`b${i}`} cx={x(xv(r[0]))} cy={y(yv(r[1]))} r={4} fill={color(r[2], true, true)} />
            ))}
            {selected.map((s) => (
              <circle key={s.rule_id} cx={x(xv(s.lift))} cy={y(yv(s.q_value))} r={9} fill="none" stroke={C.ink} strokeWidth={2} />
            ))}
            <text x={x(0.03) + 6} y={y(-Math.log10(0.05)) - 8} style={svgText(16, C.ochre)}>q = 0.05</text>
            <text x={(70 + W - 20) / 2} y={H + 6} textAnchor="middle" style={svgText(18, C.ink2, F.sans)}>lift（對數刻度）</text>
            <text x={14} y={y(yMax / 2)} transform={`rotate(-90 14 ${y(yMax / 2)})`} textAnchor="middle" style={svgText(18, C.ink2, F.sans)}>−log<tspan baselineShift="sub" fontSize={13}>10</tspan> q</text>
          </svg>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16, paddingTop: 4 }}>
            <div><Key color={C.rule} label="不顯著（q ≥ 0.05）" /></div>
            <div><Key color={C.riskSoft} label="顯著但只沾單一條件的光" /></div>
            <div><Key color={C.risk} label="productive 風險規則" /></div>
            <div><Key color={C.protect} label="productive 保護規則" /></div>
            <div><Key color={C.ink} label="交接給 D 的 19 條" hollow /></div>
            <Side style={{ marginTop: 18 }}>
              <Mono color={C.ink}>{int(f.significant)}</Mono> 條顯著，但其中只有 <Mono color={C.ink}>{f.productive}</Mono> 條是 productive：其他多半是「婚姻不太快樂＋任一條件」，強度全來自婚姻那一項。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

// Labelled points of the contrast plot: [label, label x (women), label y (men)] in data units;
// the labels sit in the empty corners with a leader line to their point.
const CONTRAST_LABELS: Record<string, [string, number, number]> = {
  'income_3=無收入或未回答': ['無收入或未答', 0.6, 1.75],
  'children_3=3個以上': ['3 個以上小孩', 0.6, 2.5],
  'work_status=全職': ['全職', 2.2, 0.62],
  'religiosity_3=低(幾乎不去教堂)': ['幾乎不去教堂', 2.2, 0.85],
  'marriage_happiness=不太快樂': ['婚姻不太快樂', 1.25, 3.0],
  'marriage_happiness=很快樂': ['婚姻很快樂', 0.6, 0.42],
};

const ContrastPage: Page = () => {
  const singles = data.e.contrast.singles;
  const S = 600;
  const s = log(0.3, 3.5, 60, S - 20);
  const sy = log(0.3, 3.5, S - 60, 20);
  const sig = data.e.contrast.singles_significant;
  const ror = (v: number) => fx(v);
  return (
    <Frame section="§3 男女分開的規則（E）" source="results/rules_by_sex/sex_contrast.csv（比率比 = 有條件者 ÷ 沒條件者的外遇比例）">
      <Head kicker="§3 對比集探勘 · contrast sets" title={`男女的作用大多一樣：${singles.length} 個條件中 ${singles.length - sig} 個沒差別`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${S + 40}px 1fr`, columnGap: 50 }}>
          <svg width={S + 40} height={S + 20}>
            {[0.5, 1, 2, 3].map((t) => (
              <g key={t}>
                <line x1={s(t)} x2={s(t)} y1={20} y2={S - 60} stroke={t === 1 ? C.ink3 : C.grid} />
                <line x1={60} x2={S - 20} y1={sy(t)} y2={sy(t)} stroke={t === 1 ? C.ink3 : C.grid} />
                <text x={s(t)} y={S - 36} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
                <text x={50} y={sy(t) + 6} textAnchor="end" style={svgText(17, C.ink3)}>{t}</text>
              </g>
            ))}
            <line x1={s(0.3)} y1={sy(0.3)} x2={s(3.5)} y2={sy(3.5)} stroke={C.ochre} strokeDasharray="6 5" />
            <text x={s(0.32)} y={sy(3.3)} style={svgText(16, C.ochre, F.sans)}>虛線 = 男女一樣</text>
            {singles.map((r) => {
              const lab = CONTRAST_LABELS[r.antecedent];
              if (!lab) return null;
              const [px, py] = [s(r.rate_ratio_women), sy(r.rate_ratio_men)];
              const [lx, ly] = [s(lab[1]), sy(lab[2])];
              const right = lab[1] > r.rate_ratio_women;
              return (
                <g key={r.antecedent}>
                  <line x1={px} y1={py} x2={lx + (right ? -6 : 6)} y2={ly - 6} stroke={C.ink3} strokeWidth={1} />
                  <text x={lx} y={ly} textAnchor={right ? 'start' : 'end'} style={svgText(18, r.q_single < 0.05 ? C.risk : C.ink, F.sans)}>{lab[0]}</text>
                </g>
              );
            })}
            {singles.map((r) => {
              const flagged = r.q_single < 0.05;
              return <circle key={r.antecedent} cx={s(r.rate_ratio_women)} cy={sy(r.rate_ratio_men)} r={flagged ? 9 : 6} fill={flagged ? C.risk : C.ink2} fillOpacity={flagged ? 1 : 0.55} stroke={C.paper} strokeWidth={1} />;
            })}
            <text x={(S + 40) / 2} y={S + 12} textAnchor="middle" style={svgText(19, C.ink2, F.sans)}>女性的比率比（對數）</text>
            <text x={14} y={S / 2} transform={`rotate(-90 14 ${S / 2})`} textAnchor="middle" style={svgText(19, C.ink2, F.sans)}>男性的比率比（對數）</text>
          </svg>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
            <Table
              size={21}
              rowHeight={54}
              headSize={18}
              cols={[
                { label: '條件', width: 210, render: (r: (typeof singles)[number]) => rulePhrase(r.antecedent) },
                { label: '男 n', width: 95, align: 'right', mono: true, render: (r) => int(r.n_men) },
                { label: '男', width: 90, align: 'right', mono: true, render: (r) => ror(r.rate_ratio_men) },
                { label: '女 n', width: 95, align: 'right', mono: true, render: (r) => int(r.n_women) },
                { label: '女', width: 90, align: 'right', mono: true, render: (r) => ror(r.rate_ratio_women) },
                { label: '男 ÷ 女', width: 110, align: 'right', mono: true, render: (r) => ror(r.ratio_of_ratios) },
                { label: 'p', width: 150, align: 'right', mono: true, render: (r) => pval(r.p_value) },
                { label: 'BH q', width: 100, align: 'right', mono: true, render: (r) => <span style={{ color: r.q_single < 0.05 ? C.risk : C.ink }}>{fx(r.q_single, 3)}</span> },
              ]}
              rows={singles.filter((r) => r.q_single < 0.1).sort((a, b) => a.q_single - b.q_single)}
            />
            <Side>
              方法：每個條件在男、女內各算比率比，檢定兩個 <Mono color={C.ink}>ln(比率比)</Mono> 的差（z 檢定）。BH 分兩族校正：{singles.length} 個單一條件一族，只有上面 <Mono color={C.ink}>{sig}</Mono> 個 q &lt; 0.05。
            </Side>
            <Side>
              全部 <Mono color={C.ink}>{int(data.e.contrast.shared_itemsets)}</Mono> 個男女都有的項目集（1–3 個條件）一起校正，最小 q = <Mono color={C.ink}>{fx(data.e.contrast.itemsets_min_q, 3)}</Mono>：<Mark>{data.e.contrast.itemsets_significant} 個</Mark>有顯著差別。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const KIND_ZH: Record<string, string> = { strongest: '最強', synergy: '加乘', sex_specific: '男女不同' };

const ERulesPage: Page = () => {
  const sel = data.e.selected;
  const domain: [number, number] = [0.08, 4];
  const W = 360;
  const x = log(domain[0], domain[1], 10, W - 10);
  const column = (sex: string) => {
    const rows = sel.filter((s) => s.sex === sex);
    const pass = rows.filter((s) => rule(s.rule_id).holdout_status === 'pass').length;
    const right = rows.filter((s) => {
      const r = rule(s.rule_id);
      return r.direction === 'risk' ? r.holdout_lift > 1 : r.holdout_lift < 1;
    }).length;
    return (
      <div>
        <div style={{ fontFamily: F.serif, fontSize: 28, fontWeight: 700, borderBottom: `2.5px solid ${C.ink}`, paddingBottom: 8, display: 'flex', justifyContent: 'space-between' }}>
          <span>{sex === '男' ? '已婚男性' : '已婚女性'}</span>
          <svg width={W} height={30} style={{ marginRight: 150 }}>
            {[0.1, 0.25, 0.5, 1, 2, 4].map((t) => <text key={t} x={x(t)} y={24} textAnchor="middle" style={svgText(15, C.ink3)}>{t}</text>)}
          </svg>
        </div>
        {rows.map((s) => {
          const r = rule(s.rule_id);
          return (
            <div key={s.rule_id} style={{ display: 'grid', gridTemplateColumns: `290px ${W}px 150px`, alignItems: 'center', height: 60, borderBottom: `1px solid ${C.grid}` }}>
              <div style={{ lineHeight: 1.2 }}>
                <div style={{ fontSize: 20 }}>{rulePhrase(s.antecedent)}</div>
                <div style={{ fontFamily: F.mono, fontSize: 14, color: C.ink3 }}>{s.rule_id} · {KIND_ZH[s.kind]} · n {s.n}</div>
              </div>
              <svg width={W} height={40}>
                <line x1={x(1)} x2={x(1)} y1={0} y2={40} stroke={C.ink3} />
                <Dumbbell x={x} y={20} from={r.discovery_lift} to={r.holdout_lift} lo={Math.max(r.holdout_lift_low, domain[0])} hi={Math.min(r.holdout_lift_high, domain[1])} color={dirColor(r.direction)} />
              </svg>
              <div style={{ fontFamily: F.mono, fontSize: 19, textAlign: 'right', color: r.holdout_status === 'pass' ? C.ink : C.ink3 }}>
                {fx(r.discovery_lift)} → <b>{fx(r.holdout_lift)}</b>
              </div>
            </div>
          );
        })}
        <div style={{ fontFamily: F.mono, fontSize: 19, color: C.ink2, marginTop: 14 }}>
          驗證組方向對 <b style={{ color: C.ink }}>{right} / {rows.length}</b> · CI 在宣稱一側 <b style={{ color: C.ink }}>{pass} / {rows.length}</b>
        </div>
      </div>
    );
  };
  return (
    <Frame section="§3 男女分開的規則（E）" source="results/final/rule_metrics.csv（○ 探索組，● 驗證組，色帶 = 95% CI；灰字 = CI 沒有整段在宣稱一側）">
      <Head kicker="§3 E 的規則 · 探索 → 驗證" title="E 的 19 條規則，在驗證組各剩多少" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: '800px 800px', columnGap: 80 }}>
          {column('男')}
          {column('女')}
        </div>
      </Body>
    </Frame>
  );
};

const InteractionPage: Page = () => {
  const disc = data.e.interactions.discovery;
  const hold = data.e.interactions.holdout;
  const W = 780;
  const x = log(0.7, 5, 170, W - 160);
  const panel = (id: string, title: string) => {
    const d = disc.find((r) => r.hypothesis_id === id)!;
    const h = hold.find((r) => r.hypothesis_id === id)!;
    const groups = [
      { label: '40 歲以下', dk: 'a', y: 86 },
      { label: '50 歲以上', dk: 'b', y: 226 },
    ] as const;
    const sizes = (r: typeof d, k: 'a' | 'b') => (k === 'a' ? [r.n_exposure_a, r.n_reference_a] : [r.n_exposure_b, r.n_reference_b]);
    const get = (r: typeof d, k: 'a' | 'b') =>
      k === 'a' ? [r.rate_ratio_a, r.ratio_low_a, r.ratio_high_a] : [r.rate_ratio_b, r.ratio_low_b, r.ratio_high_b];
    return (
      <div>
        <div style={{ fontFamily: F.serif, fontSize: 30, fontWeight: 700, borderBottom: `2.5px solid ${C.ink}`, paddingBottom: 8 }}>{title}</div>
        <svg width={W} height={330}>
          {[1, 2, 3, 4].map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={34} y2={278} stroke={t === 1 ? C.ink3 : C.grid} />
              <text x={x(t)} y={306} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
            </g>
          ))}
          <text x={W - 4} y={24} textAnchor="end" style={svgText(16, C.ink3, F.sans)}>探索 → 驗證</text>
          {groups.map((g) => {
            const [dv, dl, dh] = get(d, g.dk);
            const [hv, hl, hh] = get(h, g.dk);
            return (
              <g key={g.label}>
                <text x={0} y={g.y} style={svgText(21, C.ink, F.sans)}>{g.label}</text>
                <text x={0} y={g.y + 26} style={svgText(15, C.ink3)}>{int(sizes(d, g.dk)[0])} vs {int(sizes(d, g.dk)[1])} 人</text>
                <line x1={x(dl)} x2={x(Math.min(dh, 5))} y1={g.y - 12} y2={g.y - 12} stroke={C.ink3} strokeWidth={2} />
                <circle cx={x(dv)} cy={g.y - 12} r={7} fill={C.paper} stroke={C.ink2} strokeWidth={2} />
                <line x1={x(hl)} x2={x(Math.min(hh, 5))} y1={g.y + 14} y2={g.y + 14} stroke={C.risk} strokeWidth={3} />
                <circle cx={x(hv)} cy={g.y + 14} r={8} fill={C.risk} />
                <text x={W - 4} y={g.y + 8} textAnchor="end" style={svgText(20, C.ink)}>{fx(dv)} → <tspan fontWeight={700}>{fx(hv)}</tspan></text>
              </g>
            );
          })}
        </svg>
        <div style={{ fontFamily: F.mono, fontSize: 21, lineHeight: 1.7 }}>
          <div style={{ color: C.ink2 }}>探索：比率的比 {fx(d.ratio_of_ratios)}，p = {pval(d.p_value)}</div>
          <div><b>驗證：比率的比 {fx(h.ratio_of_ratios)}，p = {pval(h.p_value)}</b></div>
        </div>
      </div>
    );
  };
  return (
    <Frame section="§3 男女分開的規則（E）" source="results/interactions/{discovery,holdout}/interactions.csv">
      <Head kicker="§3 交互作用假設 · E 提出，D 驗證" title={`「還算快樂」對年輕人比較傷？驗證組：女 ${fx(hold.find((r) => r.hypothesis_id === 'E-I02')!.ratio_of_ratios)} 倍、男 ${fx(hold.find((r) => r.hypothesis_id === 'E-I01')!.ratio_of_ratios)} 倍`} lede="比率比 = 婚姻「還算快樂」÷「很快樂」的外遇比例；○ 探索組，● 驗證組，線 = 95% CI。" />
      <Body top={BODY_LEDE + 10}>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px ${W}px`, columnGap: 120 }}>
          {panel('E-I01', '已婚男性')}
          {panel('E-I02', '已婚女性')}
        </div>
        <div style={{ fontSize: 22, color: C.ink2, marginTop: 26, lineHeight: 1.6 }}>
          方法：兩個年齡組 ln(比率比) 之差的 z 檢定（「比率的比」= 40 歲以下的比率比 ÷ 50 歲以上的比率比）。只測 2 個事先寫好的假設，所以不再做多重比較校正。人數 = 探索組「還算快樂」vs「很快樂」。
        </div>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- §4 validation

const ChecksPage: Page = () => {
  const tested = data.checks.filter((c) => c.source !== 'tree').reduce((sum, c) => sum + c.rules, 0);
  const rows: [string, string, string, string][] = [
    ['換一批人', `驗證組 ${int(data.gss.holdout.n)} 人`, `lift + Wilson 95% CI；單尾精確二項檢定 → BH（${tested} 條一起）`, 'CI 整段在 1 的宣稱一側；q < 0.05'],
    ['三個年代', '1990s · 2000s · 2010 後', '各年代分開算 lift', '三個年代都在宣稱一側'],
    ['沒離過婚', `${int(data.gss.never_divorced.n)} 人（${pct(data.gss.never_divorced.rate)}）`, 'lift + Wilson 95% CI', 'CI 整段在宣稱一側'],
    ['加權', 'GSS 調查權重', 'Σw·y ÷ Σw；有效樣本數 (Σw)² ÷ Σw²', 'CI 整段在宣稱一側'],
    ['決策樹', '探索組長樹、驗證組評分', '樹是否也用到規則的欄位', '只比較，不計入'],
  ];
  return (
    <Frame section="§4 驗證（D）" source="scripts/validate_rules.py · docs/rule_validation.md">
      <Head kicker="§4 驗證設計" title="每條規則重測四次，標準全部寫成數字" />
      <Body>
        <Table
          size={23}
          rowHeight={78}
          cols={[
            { label: '檢查', width: 190, render: (r: [string, string, string, string]) => <span style={{ fontFamily: F.serif, fontSize: 29, fontWeight: 700 }}>{r[0]}</span> },
            { label: '資料', width: 340, render: (r) => r[1] },
            { label: '算什麼', width: 680, render: (r) => r[2] },
            { label: '通過的數字標準', width: 470, render: (r) => <b>{r[3]}</b> },
          ]}
          rows={rows}
        />
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: 56, marginTop: 30, alignItems: 'start' }}>
          <div style={{ fontFamily: F.mono, fontSize: 21, lineHeight: 1.7, background: C.paper2, padding: '16px 24px', borderLeft: `3px solid ${C.ink}` }}>
            <div style={{ color: C.ink3, fontFamily: F.sans, fontSize: 19 }}>Wilson 95% CI（z = 1.96，p = 符合者中的外遇比例，n = 符合人數）</div>
            ( p + z²/2n ± z·√( p(1−p)/n + z²/4n² ) ) ÷ ( 1 + z²/n )
            <div>lift 的 CI = 比例的 CI ÷ 族群平均</div>
          </div>
          <Side>
            lift = 符合條件者的外遇比例 ÷ 同一群人的外遇比例（驗證組、某個年代、沒離過婚者，或規則自己的族群，例如已婚男性）。涵蓋<b style={{ color: C.ink }}>不到 30 人</b>就不判定。
          </Side>
        </div>
      </Body>
    </Frame>
  );
};

const NumbersPage: Page = () => {
  const label: Record<string, string> = { proposal: '提案的 7 個說法', C: 'C 全體樣本規則', E: 'E 男女分開規則', tree: '決策樹葉節點' };
  const rows = data.checks;
  const sum = (k: keyof (typeof rows)[number]) => rows.filter((r) => r.source !== 'tree').reduce((s, r) => s + num(r[k] as number), 0);
  const total = {
    source: 'total', rules: sum('rules'), holdout_claimed_side: sum('holdout_claimed_side'), holdout_ci_claimed_side: sum('holdout_ci_claimed_side'),
    holdout_q_below_005: sum('holdout_q_below_005'), eras_same_side: sum('eras_same_side'), never_divorced_ci_claimed_side: sum('never_divorced_ci_claimed_side'),
    never_divorced_not_applicable: 0, weighted_ci_claimed_side: sum('weighted_ci_claimed_side'),
  };
  type Row = typeof total;
  const all = [...rows.filter((r) => r.source !== 'tree').map((r) => r as unknown as Row), total, rows.find((r) => r.source === 'tree') as unknown as Row];
  const frac = (a: number, b: number) => (
    <span>
      <b style={{ fontSize: 30 }}>{a}</b>
      <span style={{ color: C.ink3 }}> / {b}</span>
    </span>
  );
  const e = rows.find((r) => r.source === 'E')!;
  const tree = rows.find((r) => r.source === 'tree')!;
  const wrong = data.rules.filter((r) => (r.direction === 'risk' ? r.holdout_lift <= 1 : r.holdout_lift >= 1));
  return (
    <Frame section="§4 驗證（D）" source="results/final/check_summary.csv · results/validation/full/rule_checks.csv">
      <Head kicker="§4 驗證結果" title="73 條規則的重測結果，用數字看" />
      <Body>
        <Table
          size={24}
          rowHeight={76}
          headSize={19}
          stripe={(r) => r.source === 'total'}
          cols={[
            { label: '來源', width: 300, render: (r: Row) => (r.source === 'total' ? <b>合計（不含葉節點）</b> : label[r.source]) },
            { label: '驗證組方向對', width: 210, align: 'right', mono: true, render: (r) => frac(r.holdout_claimed_side, r.rules) },
            { label: '驗證組 CI 在宣稱一側', width: 260, align: 'right', mono: true, render: (r) => frac(r.holdout_ci_claimed_side, r.rules) },
            { label: 'BH q < 0.05', width: 200, align: 'right', mono: true, render: (r) => (r.source === 'tree' ? <span style={{ color: C.ink3 }}>—</span> : frac(r.holdout_q_below_005, r.rules)) },
            { label: '三個年代同側', width: 220, align: 'right', mono: true, render: (r) => frac(r.eras_same_side, r.rules) },
            { label: '沒離過婚 CI', width: 220, align: 'right', mono: true, render: (r) => <>{frac(r.never_divorced_ci_claimed_side, r.rules - r.never_divorced_not_applicable)}{r.never_divorced_not_applicable ? <span style={{ color: C.ink3 }}>*</span> : null}</> },
            { label: '加權 CI', width: 200, align: 'right', mono: true, render: (r) => frac(r.weighted_ci_claimed_side, r.rules) },
          ]}
          rows={all}
        />
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: 64, marginTop: 34 }}>
          <Side>
            最大的落差在「驗證組 CI」：E 的 {e.rules} 條只有 <Mono color={C.ink}>{e.holdout_ci_claimed_side}</Mono> 條通過，但 <Mono color={C.ink}>{e.holdout_claimed_side}</Mono> 條方向是對的——每條在驗證組只有幾十到一百多人，檢定力不夠。
          </Side>
          <Side>
            方向錯的 {wrong.length} 條：{wrong.map((r) => (r.source === 'proposal' ? `${r.rule_id}「${rulePhrase(r.antecedent)}」` : r.rule_id)).join('、')}。* 葉節點有 {tree.never_divorced_not_applicable} 個本身就要求「曾離婚」，不能只看沒離過婚的人，分母扣掉。
          </Side>
        </div>
      </Body>
    </Frame>
  );
};

const ShrinkPage: Page = () => {
  const W = 1060;
  const H = 640;
  const x = log(0.045, 4.5, 70, W - 10);
  const y = log(0.012, 6, H - 50, 10);
  const closer = mined.filter((r) => r.closer_to_1).length;
  const retained = median(mined.map((r) => num(r.retained)));
  const small = mined.filter((r) => r.discovery_n < 200);
  const large = mined.filter((r) => r.discovery_n >= 200);
  const flipped = mined.filter((r) => num(r.retained) < 0);
  // Label anchors in data units (discovery lift, holdout lift), placed in empty areas with a leader line.
  const labels: Record<string, [number, number]> = {
    C01: [2.2, 4.4], C28: [0.075, 3.2], C36: [0.11, 1.45], 'E-FX02': [1.3, 0.42], 'E-FS02': [1.3, 0.3], C24: [1.3, 0.215],
  };
  return (
    <Frame section="§4 驗證（D）" source="results/final/rule_metrics.csv（66 條 C、E 規則；線 = 驗證組 95% CI）">
      <Head kicker="§4 探索 vs 驗證 · winner's curse" title={`挑出來的規則會縮水：${closer} / ${mined.length} 條往 1 靠近`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 56 }}>
          <svg width={W} height={H + 20}>
            {LIFT_TICKS.map((t) => (
              <g key={t}>
                <line x1={x(t)} x2={x(t)} y1={10} y2={H - 50} stroke={t === 1 ? C.ink3 : C.grid} />
                <text x={x(t)} y={H - 26} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
              </g>
            ))}
            {[0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 4].map((t) => (
              <g key={t}>
                <line x1={70} x2={W - 10} y1={y(t)} y2={y(t)} stroke={t === 1 ? C.ink3 : C.grid} />
                <text x={60} y={y(t) + 6} textAnchor="end" style={svgText(17, C.ink3)}>{t}</text>
              </g>
            ))}
            <line x1={x(0.045)} y1={y(0.045)} x2={x(4.5)} y2={y(4.5)} stroke={C.ochre} strokeWidth={2} strokeDasharray="7 6" />
            <text x={x(0.06)} y={y(0.06) + 30} style={svgText(17, C.ochre, F.sans)}>對角線 = 完全重現</text>
            {mined.map((r) => (
              <line key={`ci${r.rule_id}`} x1={x(r.discovery_lift)} x2={x(r.discovery_lift)} y1={y(Math.max(r.holdout_lift_low, 0.012))} y2={y(Math.min(r.holdout_lift_high, 6))} stroke={dirColor(r.direction)} strokeOpacity={0.3} strokeWidth={2} />
            ))}
            {mined.map((r) =>
              r.source === 'C' ? (
                <circle key={r.rule_id} cx={x(r.discovery_lift)} cy={y(r.holdout_lift)} r={7} fill={dirColor(r.direction)} stroke={C.paper} strokeWidth={1.5} />
              ) : (
                <rect key={r.rule_id} x={x(r.discovery_lift) - 6.5} y={y(r.holdout_lift) - 6.5} width={13} height={13} fill={dirColor(r.direction)} stroke={C.paper} strokeWidth={1.5} />
              ),
            )}
            {Object.entries(labels).map(([id, [lx, ly]]) => {
              const r = rule(id);
              const left = lx < r.discovery_lift;
              return (
                <g key={id}>
                  <line x1={x(r.discovery_lift)} y1={y(r.holdout_lift)} x2={x(lx) + (left ? 4 : -4)} y2={y(ly) - 6} stroke={C.ink3} strokeWidth={1} />
                  <text x={x(lx)} y={y(ly)} textAnchor={left ? 'end' : 'start'} style={svgText(17, C.ink)}>
                    {id} {fx(r.discovery_lift)} → {fx(r.holdout_lift)}
                  </text>
                </g>
              );
            })}
            <text x={(70 + W) / 2} y={H + 12} textAnchor="middle" style={svgText(19, C.ink2, F.sans)}>探索組 lift（對數）</text>
            <text x={14} y={(H - 40) / 2} transform={`rotate(-90 14 ${(H - 40) / 2})`} textAnchor="middle" style={svgText(19, C.ink2, F.sans)}>驗證組 lift（對數）</text>
          </svg>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
            <div>
              <Key color={C.ink2} label="C 規則" />
              <Key color={C.ink2} label="E 規則" shape="square" />
            </div>
            {[
              [`${closer} / ${mined.length}`, '條規則的 lift 在驗證組更接近 1'],
              [pct(retained, 0), '中位數保留的效果（ln 驗證 ÷ ln 探索）'],
              [`${pct(median(small.map((r) => num(r.retained))), 0)} vs ${pct(median(large.map((r) => num(r.retained))), 0)}`, `探索組 < 200 人（${small.length} 條）vs ≥ 200 人（${large.length} 條）`],
              [`${flipped.length}`, `條跑到 1 的另一側：${flipped.map((r) => r.rule_id).join('、')}`],
            ].map(([big, small2]) => (
              <div key={small2} style={{ borderTop: `1px solid ${C.rule}`, paddingTop: 10 }}>
                <div style={{ fontFamily: F.mono, fontSize: 40, fontWeight: 600 }}>{big}</div>
                <div style={{ fontSize: 21, color: C.ink2, lineHeight: 1.45 }}>{small2}</div>
              </div>
            ))}
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const FailurePage: Page = () => {
  const W = 1680;
  const x = log(80, 5000, 190, W - 20);
  const pass = mined.filter((r) => r.holdout_status === 'pass');
  const fail = mined.filter((r) => r.holdout_status !== 'pass');
  const groups = [
    { label: '驗證組 CI 通過', rows: pass, y: 90, color: C.ink },
    { label: '沒通過', rows: fail, y: 250, color: C.risk },
  ];
  const jitter = (i: number) => ((i * 37) % 11) * 6 - 30;
  const watch = [...mined].sort((a, b) => num(a.retained) - num(b.retained)).slice(0, 6);
  return (
    <Frame section="§4 驗證（D）" source="results/final/rule_metrics.csv · results/validation/full/rule_checks.csv">
      <Head kicker="§4 什麼樣的規則會失敗" title={`沒通過的規則，探索組人數中位數只有 ${Math.round(median(fail.map((r) => r.discovery_n)))} 人`} />
      <Body>
        <svg width={W} height={360}>
          {[100, 200, 500, 1000, 2000, 4000].map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={30} y2={310} stroke={C.grid} />
              <text x={x(t)} y={338} textAnchor="middle" style={svgText(17, C.ink3)}>{int(t)}</text>
            </g>
          ))}
          {groups.map((g) => {
            const m = median(g.rows.map((r) => r.discovery_n));
            return (
              <g key={g.label}>
                <text x={0} y={g.y + 6} style={svgText(22, C.ink, F.sans)}>{g.label}</text>
                <text x={0} y={g.y + 34} style={svgText(17, C.ink3)}>{g.rows.length} 條</text>
                {g.rows.map((r, i) => (
                  <circle key={r.rule_id} cx={x(r.discovery_n)} cy={g.y + jitter(i)} r={6} fill={g.color} fillOpacity={0.55} />
                ))}
                <line x1={x(m)} x2={x(m)} y1={g.y - 44} y2={g.y + 44} stroke={g.color} strokeWidth={3} />
                <text x={x(m) + 8} y={g.y - 50} style={svgText(19, g.color)}>中位數 {int(m)}</text>
              </g>
            );
          })}
          <text x={(190 + W) / 2} y={360} textAnchor="middle" style={svgText(18, C.ink2, F.sans)}>探索組涵蓋人數（對數）</text>
        </svg>
        <div style={{ display: 'grid', gridTemplateColumns: '1100px 1fr', columnGap: 50, marginTop: 10 }}>
          <Table
            size={21}
            rowHeight={44}
            cols={[
              { label: '保留最少的 6 條', width: 560, render: (r: Rule) => <><Mono size={16} color={C.ochre}>{r.rule_id} </Mono>{popPhrase(r.population)}：{rulePhrase(r.antecedent)}</> },
              { label: '探索 n', width: 110, align: 'right', mono: true, render: (r) => int(r.discovery_n) },
              { label: '探索 lift', width: 140, align: 'right', mono: true, render: (r) => fx(r.discovery_lift) },
              { label: '驗證 lift', width: 140, align: 'right', mono: true, render: (r) => <b>{fx(r.holdout_lift)}</b> },
              { label: '保留', width: 140, align: 'right', mono: true, render: (r) => (num(r.retained) < 0 ? <span style={{ color: C.risk }}>翻到另一側</span> : pct(num(r.retained), 0)) },
            ]}
            rows={watch}
          />
          <Side>保留 = ln(驗證 lift) ÷ ln(探索 lift)：100% 是完全重現，0 是效果消失。規則越小、越極端，越容易是雜訊；報告時引用驗證組的數字。</Side>
        </div>
      </Body>
    </Frame>
  );
};

type TreeNode = { split?: string; no?: TreeNode; yes?: TreeNode; n?: number; affairs?: number };
const SPLIT_ZH: Record<string, string> = {
  'ever_divorced=是': '曾離婚', 'sex=男': '男性', 'sex=女': '女性', 'marriage_happiness=很快樂': '婚姻很快樂',
  'income_3=低': '低收入', 'attitude=總是錯': '認為外遇總是錯', 'attitude=(missing)': '態度沒回答',
  'marital_now=已婚': '目前已婚', 'age_group=30-39歲': '30–39 歲',
};

const TreePage: Page = () => {
  const root = data.tree.structure as unknown as TreeNode;
  const leaves = data.tree.leaves;
  const ROW = 41;
  const DX = 196;
  const X0 = 12;
  const LEAF_X = X0 + 4 * DX + 40;
  type Placed = { x: number; y: number; node: TreeNode; leaf?: number };
  const placed: Placed[] = [];
  const edges: { x1: number; y1: number; x2: number; y2: number; yes: boolean }[] = [];
  let leafIndex = 0;
  const place = (node: TreeNode, depth: number): number => {
    if (!node.split) {
      const y = 22 + leafIndex * ROW;
      placed.push({ x: LEAF_X, y, node, leaf: leafIndex });
      leafIndex += 1;
      return y;
    }
    const yNo = place(node.no!, depth + 1);
    const yYes = place(node.yes!, depth + 1);
    const y = (yNo + yYes) / 2;
    const x = X0 + depth * DX;
    placed.push({ x, y, node });
    const childX = (child: TreeNode) => (child.split ? X0 + (depth + 1) * DX : LEAF_X);
    edges.push({ x1: x, y1: y, x2: childX(node.no!), y2: yNo, yes: false });
    edges.push({ x1: x, y1: y, x2: childX(node.yes!), y2: yYes, yes: true });
    return y;
  };
  place(root, 0);
  const base = data.gss.discovery.rate;
  const bx = lin(0, 0.6, LEAF_X + 300, LEAF_X + 300 + 360);
  return (
    <Frame section="§4 驗證（D）" source="results/validation/full/tree.txt · tree_leaf_checks.csv（○ 探索組，● 驗證組）">
      <Head kicker="§4 決策樹 CART · 深度 4 · 每葉 ≥ 200 人" title="決策樹先分「曾離婚」，再分態度與性別" />
      <Body top={BODY - 6}>
        <svg width={1680} height={716}>
          {edges.map((e, i) => (
            <path key={i} d={`M ${e.x1} ${e.y1} H ${e.x1 + 26} V ${e.y2} H ${e.x2}`} fill="none" stroke={e.yes ? C.ink : C.ink3} strokeWidth={e.yes ? 2.2 : 1.4} strokeDasharray={e.yes ? undefined : '4 4'} />
          ))}
          {placed.filter((p) => p.node.split).map((p, i) => (
            <g key={`n${i}`}>
              <circle cx={p.x} cy={p.y} r={6} fill={C.ink} />
              <text x={p.x + 10} y={p.y - 10} style={svgText(18, C.ink, F.sans)}>{SPLIT_ZH[p.node.split!] ?? p.node.split}？</text>
            </g>
          ))}
          {[0, 0.2, 0.4, 0.6].map((t) => (
            <g key={t}>
              <line x1={bx(t)} x2={bx(t)} y1={4} y2={16 * ROW + 6} stroke={C.grid} />
              <text x={bx(t)} y={16 * ROW + 26} textAnchor="middle" style={svgText(15, C.ink3)}>{t * 100}%</text>
            </g>
          ))}
          <line x1={bx(base)} x2={bx(base)} y1={4} y2={16 * ROW + 6} stroke={C.ochre} strokeDasharray="5 4" />
          <text x={bx(base)} y={16 * ROW + 44} textAnchor="middle" style={svgText(15, C.ochre)}>平均 {pct(base)}</text>
          {placed.filter((p) => p.leaf !== undefined).map((p) => {
            const leaf = leaves[p.leaf!];
            const color = leaf.discovery_rate > base ? C.risk : C.protect;
            return (
              <g key={leaf.rule_id}>
                <text x={p.x + 8} y={p.y + 6} style={svgText(17, C.ochre)}>{leaf.rule_id}</text>
                <text x={p.x + 60} y={p.y + 6} style={svgText(17, C.ink3)}>n {leaf.discovery_n}</text>
                <text x={p.x + 160} y={p.y + 6} style={svgText(19, C.ink)}>{pct(leaf.discovery_rate, 0)}</text>
                <line x1={bx(Math.min(leaf.discovery_rate, leaf.holdout_rate))} x2={bx(Math.max(leaf.discovery_rate, leaf.holdout_rate))} y1={p.y} y2={p.y} stroke={C.ink3} />
                <circle cx={bx(leaf.discovery_rate)} cy={p.y} r={6} fill={C.paper} stroke={C.ink2} strokeWidth={2} />
                <circle cx={bx(leaf.holdout_rate)} cy={p.y} r={6.5} fill={color} />
                <text x={LEAF_X + 680} y={p.y + 6} style={svgText(17, C.ink2)}>驗證 {pct(leaf.holdout_rate, 1)}</text>
              </g>
            );
          })}
          <text x={0} y={16 * ROW + 44} style={svgText(16, C.ink3, F.sans)}>實線 = 是，虛線 = 否</text>
        </svg>
      </Body>
    </Frame>
  );
};

const TreeTuningPage: Page = () => {
  const cv = data.tree.cv;
  const W = 520;
  const x = lin(1, 8, 60, W - 20);
  const y = lin(0.63, 0.73, 430, 20);
  const imp = data.tree.importance.slice(0, 5);
  const ix = lin(0, 0.6, 0, 300);
  const leaves = data.tree.leaves;
  const sx = lin(0, 0.55, 50, 470);
  const sy = lin(0, 0.55, 430, 20);
  const gap = Math.max(...leaves.map((l) => Math.abs(l.holdout_rate - l.discovery_rate)));
  const best = cv.reduce((a, c) => (c['CV AUC (mean)'] > a['CV AUC (mean)'] ? c : a));
  const oneSe = cv.find((c) => c['CV AUC (mean)'] >= best['CV AUC (mean)'] - best['Standard error'])!;
  const depth4 = cv.find((c) => c['Max depth'] === 4)!;
  const IMP_ZH: Record<string, string> = { ever_divorced: '曾離婚', attitude: '外遇態度', sex: '性別', marriage_happiness: '婚姻快樂', income_3: '收入' };
  return (
    <Frame section="§4 驗證（D）" source="results/validation/full/report.md（5-fold CV，探索組）">
      <Head kicker="§4 決策樹 · 調參與重現" title="深度用交叉驗證選；葉節點比例在驗證組幾乎不變" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: '520px 520px 520px', columnGap: 60 }}>
          <div>
            <div style={{ fontSize: 23, fontWeight: 600, borderBottom: `1.5px solid ${C.ink}`, paddingBottom: 6 }}>5-fold CV AUC（± 1 SE）</div>
            <svg width={W} height={470}>
              {[0.64, 0.66, 0.68, 0.7, 0.72].map((t) => (
                <g key={t}>
                  <line x1={60} x2={W - 20} y1={y(t)} y2={y(t)} stroke={C.grid} />
                  <text x={50} y={y(t) + 6} textAnchor="end" style={svgText(16, C.ink3)}>{t.toFixed(2)}</text>
                </g>
              ))}
              <polyline points={cv.map((c) => `${x(c['Max depth'])},${y(c['CV AUC (mean)'])}`).join(' ')} fill="none" stroke={C.ink} strokeWidth={2.5} />
              {cv.map((c) => (
                <g key={c['Max depth']}>
                  <line x1={x(c['Max depth'])} x2={x(c['Max depth'])} y1={y(c['CV AUC (mean)'] - c['Standard error'])} y2={y(c['CV AUC (mean)'] + c['Standard error'])} stroke={C.ink2} strokeWidth={2} />
                  <circle cx={x(c['Max depth'])} cy={y(c['CV AUC (mean)'])} r={c['Max depth'] === 4 ? 9 : 6} fill={c['Max depth'] === 4 ? C.risk : C.ink} />
                  <text x={x(c['Max depth'])} y={458} textAnchor="middle" style={svgText(16, C.ink3)}>{c['Max depth']}</text>
                </g>
              ))}
            </svg>
            <div style={{ fontSize: 20, color: C.ink2, lineHeight: 1.5 }}>
              1-SE 法則選深度 {oneSe['Max depth']}；為了放得進投影片用深度 4（AUC 只少 {fx(oneSe['CV AUC (mean)'] - depth4['CV AUC (mean)'], 3)}）。驗證組 AUC <Mono color={C.ink}>{fx(data.tree.auc.holdout, 3)}</Mono>。
            </div>
          </div>
          <div>
            <div style={{ fontSize: 23, fontWeight: 600, borderBottom: `1.5px solid ${C.ink}`, paddingBottom: 6 }}>特徵重要性（Gini 減少量）</div>
            <svg width={W} height={470}>
              {imp.map((m, i) => (
                <g key={m.Column}>
                  <text x={0} y={56 + i * 84} style={svgText(21, C.ink, F.sans)}>{IMP_ZH[m.Column] ?? m.Column}</text>
                  <rect x={130} y={34 + i * 84} width={ix(m.Importance)} height={32} fill={i < 2 ? C.ochre : C.ink} />
                  <text x={140 + ix(m.Importance)} y={58 + i * 84} style={svgText(20, C.ink)}>{fx(m.Importance, 3)}</text>
                </g>
              ))}
            </svg>
            <div style={{ fontSize: 20, color: C.ink2, lineHeight: 1.5 }}>前兩名（赭色）都可能是外遇之後的結果；宗教和小孩完全沒被用到。</div>
          </div>
          <div>
            <div style={{ fontSize: 23, fontWeight: 600, borderBottom: `1.5px solid ${C.ink}`, paddingBottom: 6 }}>{leaves.length} 個葉節點：外遇比例，探索 vs 驗證</div>
            <svg width={W} height={470}>
              {[0, 0.1, 0.2, 0.3, 0.4, 0.5].map((t) => (
                <g key={t}>
                  <line x1={sx(t)} x2={sx(t)} y1={20} y2={430} stroke={C.grid} />
                  <line x1={50} x2={470} y1={sy(t)} y2={sy(t)} stroke={C.grid} />
                  <text x={sx(t)} y={454} textAnchor="middle" style={svgText(15, C.ink3)}>{t * 100}%</text>
                  <text x={42} y={sy(t) + 5} textAnchor="end" style={svgText(15, C.ink3)}>{t * 100}%</text>
                </g>
              ))}
              <line x1={sx(0)} y1={sy(0)} x2={sx(0.55)} y2={sy(0.55)} stroke={C.ochre} strokeDasharray="6 5" />
              {leaves.map((l) => (
                <circle key={l.rule_id} cx={sx(l.discovery_rate)} cy={sy(l.holdout_rate)} r={7} fill={l.direction === 'risk' ? C.risk : C.protect} />
              ))}
            </svg>
            <div style={{ fontSize: 20, color: C.ink2, lineHeight: 1.5 }}>橫軸探索組、縱軸驗證組。最大差距 <Mono color={C.ink}>{fx(gap * 100, 1)}</Mono> 個百分點。</div>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const DivorcePage: Page = () => {
  const ids = ['T09', 'T10', 'T11'];
  const leaves = data.tree.leaves.filter((l) => ids.includes(l.rule_id));
  const p2 = rule('P2');
  const W = 1000;
  const x = log(0.4, 3.2, 300, W - 190);
  const LEAF_LABEL: Record<string, [string, string]> = {
    T09: ['男性、婚姻不是很快樂', '認為外遇總是錯'],
    T10: ['女性、婚姻不是很快樂', '低收入'],
    T11: ['男性、婚姻很快樂', '不是 30–39 歲'],
  };
  const rows = [
    ...leaves.map((l) => ({ id: l.rule_id, label: LEAF_LABEL[l.rule_id] ?? [l.rule_id, ''], all: l.holdout_lift, never: num(l.never_divorced_lift) })),
    { id: 'P2', label: ['婚姻不太快樂', '提案的說法'], all: p2.holdout_lift, never: num(p2.never_divorced_lift) },
  ];
  return (
    <Frame section="§4 驗證（D）" source="results/validation/full/rule_checks.csv · tree_leaf_checks.csv">
      <Head kicker="§4 只看沒離過婚的人" title={`基準從 ${pct(data.gss.all.rate)} 換成 ${pct(data.gss.never_divorced.rate)}，有些結論就翻面`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 60 }}>
          <div>
            <div style={{ marginBottom: 8 }}>
              <Key color={C.ink2} label="和全體比（驗證組）" hollow />
              <Key color={C.ink} label="只和沒離過婚的人比" />
            </div>
            <svg width={W} height={560}>
              {[0.5, 1, 2, 3].map((t) => (
                <g key={t}>
                  <line x1={x(t)} x2={x(t)} y1={10} y2={510} stroke={t === 1 ? C.ink3 : C.grid} strokeWidth={t === 1 ? 2 : 1} />
                  <text x={x(t)} y={538} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
                </g>
              ))}
              <text x={W} y={22} textAnchor="end" style={svgText(16, C.ink3, F.sans)}>全體 → 沒離過婚</text>
              {rows.map((r, i) => {
                const y = 70 + i * 124;
                const color = r.never > 1 ? C.risk : C.protect;
                return (
                  <g key={r.id}>
                    <text x={0} y={y - 22} style={svgText(17, C.ochre)}>{r.id}</text>
                    <text x={0} y={y + 6} style={svgText(20, C.ink, F.sans)}>{r.label[0]}</text>
                    <text x={0} y={y + 32} style={svgText(20, C.ink, F.sans)}>{r.label[1]}</text>
                    <line x1={x(r.all)} x2={x(r.never)} y1={y} y2={y} stroke={C.ink3} strokeWidth={2} />
                    <circle cx={x(r.all)} cy={y} r={8} fill={C.paper} stroke={C.ink2} strokeWidth={2.5} />
                    <circle cx={x(r.never)} cy={y} r={9} fill={color} />
                    <text x={W} y={y + 7} textAnchor="end" style={svgText(20, C.ink)}>{fx(r.all)} → <tspan fontWeight={700}>{fx(r.never)}</tspan></text>
                  </g>
                );
              })}
            </svg>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 26, paddingTop: 30 }}>
            <Side>
              <b style={{ color: C.ink }}>為什麼要看：</b>外遇算一生；離過婚的人經歷過更多段婚姻，外遇也可能就是離婚的原因。曾離婚者 {pct(data.factors.find((f) => f.column === 'ever_divorced' && f.category === '是' && f.sex === '全部')!.rate)}，沒離過婚 {pct(data.gss.never_divorced.rate)}。
            </Side>
            <Side>
              <b style={{ color: C.ink }}>T09–T11 只是「沒有離過婚的人」</b>：和全體比像保護因素，和同樣沒離過婚的人比反而偏高。
            </Side>
            <Side>
              <b style={{ color: C.ink }}>婚姻不太快樂反而更強</b>：排除離婚後 lift 從 {fx(p2.holdout_lift)} 升到 {fx(num(p2.never_divorced_lift))}，不是離婚造成的假象。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- §5 old surveys and clustering

const ExternalPage: Page = () => {
  const claims = data.external.claims;
  const W = 900;
  const x = log(0.4, 3.4, 290, W - 20);
  const surveys = [
    { key: 'gss', label: 'GSS 已婚者', color: C.ink, shape: 'dot' as const, dy: -16 },
    { key: 'y1969', label: '1969', color: C.ochre, shape: 'square' as const, dy: 0 },
    { key: 'y1974', label: '1974（女性）', color: C.protect, shape: 'dot' as const, dy: 16 },
  ];
  const get = (c: (typeof claims)[number], key: string, f: string) => (c as unknown as Record<string, number | null>)[`${key}_${f}`];
  return (
    <Frame section="§5 舊問卷與分群" source="results/validation/external/claim_checks.csv（lift，線 = 95% CI）">
      <Head kicker="§5 外部驗證 · 1969、1974" title="提案的說法，到另外兩份問卷再測一次" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 60 }}>
          <div>
            <div style={{ marginBottom: 6 }}>
              {surveys.map((s) => <Key key={s.key} color={s.color} label={s.label} shape={s.shape} />)}
            </div>
            <svg width={W} height={600}>
              {[0.5, 1, 2, 3].map((t) => (
                <g key={t}>
                  <line x1={x(t)} x2={x(t)} y1={6} y2={566} stroke={t === 1 ? C.ink3 : C.grid} strokeWidth={t === 1 ? 2 : 1} />
                  <text x={x(t)} y={592} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
                </g>
              ))}
              {claims.map((c, i) => {
                const y = 36 + i * 70;
                return (
                  <g key={c.claim_id}>
                    <text x={0} y={y + 7} style={svgText(21, C.ink, F.sans)}>{c.label}</text>
                    <text x={0} y={y + 30} style={svgText(15, C.ink3)}>{c.claim_id} · {c.direction === 'risk' ? '宣稱風險' : '宣稱保護'}</text>
                    {surveys.map((s) => {
                      const v = get(c, s.key, 'lift');
                      if (v === null || v === undefined) return null;
                      const lo = num(get(c, s.key, 'lift_low'));
                      const hi = num(get(c, s.key, 'lift_high'));
                      const yy = y + s.dy;
                      return (
                        <g key={s.key}>
                          <line x1={x(Math.max(lo, 0.4))} x2={x(Math.min(hi, 3.4))} y1={yy} y2={yy} stroke={s.color} strokeWidth={2.5} strokeOpacity={0.6} />
                          {s.shape === 'dot' ? <circle cx={x(v)} cy={yy} r={7} fill={s.color} /> : <rect x={x(v) - 6} y={yy - 6} width={12} height={12} fill={s.color} />}
                        </g>
                      );
                    })}
                  </g>
                );
              })}
            </svg>
          </div>
          <Table
            size={21}
            rowHeight={66}
            cols={[
              { label: '說法', width: 270, render: (c: (typeof claims)[number]) => c.label },
              { label: 'GSS', width: 110, align: 'right', mono: true, render: (c) => (c.gss_lift === null ? '—' : fx(c.gss_lift)) },
              { label: '1969', width: 110, align: 'right', mono: true, render: (c) => (c.y1969_lift === null ? '—' : fx(num(c.y1969_lift))) },
              { label: '1974', width: 110, align: 'right', mono: true, render: (c) => (c.y1974_lift === null ? '—' : fx(num(c.y1974_lift))) },
            ]}
            rows={claims}
          />
        </div>
      </Body>
    </Frame>
  );
};

const YearsPage: Page = () => {
  const groups = data.external.groups.filter((g) => g.table === 'years_married');
  const W = 1040;
  const H = 560;
  const x = lin(0, 24, 80, W - 30);
  const y = lin(0, 0.55, H - 50, 10);
  const series = [
    { survey: 1974, label: '1974 Redbook（已婚女性）', color: C.ink, lx: 9.5, ly: 0.53, anchor: 'start' },
    { survey: 1969, label: '1969 Psychology Today（過去一年）', color: C.ochre, lx: 15, ly: 0.14, anchor: 'end' },
  ] as const;
  const adj = data.external.adjusted.filter((a) => a.comparison === 'married_10_years' && a.adjusted_for === 'marriage rating');
  const r74 = adj.find((a) => a.survey === 1974)!;
  const r69 = adj.find((a) => a.survey === 1969)!;
  const corr = data.external.years_age_correlation;
  return (
    <Frame section="§5 舊問卷與分群" source="results/validation/external/group_rates.csv · adjusted_ratios.csv">
      <Head kicker="§5 GSS 測不到的：結婚年數" title="結婚越久比例越高，但主要集中在前 9 年" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 56 }}>
          <svg width={W} height={H + 30}>
            {[0, 0.1, 0.2, 0.3, 0.4, 0.5].map((t) => (
              <g key={t}>
                <line x1={80} x2={W - 30} y1={y(t)} y2={y(t)} stroke={C.grid} />
                <text x={70} y={y(t) + 6} textAnchor="end" style={svgText(17, C.ink3)}>{t * 100}%</text>
              </g>
            ))}
            {[0, 5, 10, 15, 20].map((t) => (
              <text key={t} x={x(t)} y={H - 20} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
            ))}
            {series.map((s) => {
              const pts = groups.filter((g) => g.survey === s.survey).map((g) => ({ t: Number(g.row), ...g }));
              const band = [...pts.map((p) => `${x(p.t)},${y(p.high)}`), ...[...pts].reverse().map((p) => `${x(p.t)},${y(p.low)}`)].join(' ');
              return (
                <g key={s.survey}>
                  <polygon points={band} fill={s.color} fillOpacity={0.1} />
                  <polyline points={pts.map((p) => `${x(p.t)},${y(p.affair_rate)}`).join(' ')} fill="none" stroke={s.color} strokeWidth={3} />
                  {pts.map((p) => <circle key={p.t} cx={x(p.t)} cy={y(p.affair_rate)} r={6} fill={s.color} />)}
                  <text x={x(s.lx)} y={y(s.ly)} textAnchor={s.anchor} style={svgText(19, s.color, F.sans)}>{s.label}</text>
                </g>
              );
            })}
            <text x={(80 + W) / 2} y={H + 18} textAnchor="middle" style={svgText(19, C.ink2, F.sans)}>結婚年數（年，各組的代表值）</text>
          </svg>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 24, paddingTop: 10 }}>
            <Side>
              1974：第一年 <Mono color={C.ink}>{pct(groups.find((g) => g.survey === 1974 && g.row === '0.5')!.affair_rate)}</Mono>，第 9 年左右 <Mono color={C.ink}>{pct(groups.find((g) => g.survey === 1974 && g.row === '9.0')?.affair_rate ?? groups.find((g) => g.survey === 1974 && g.row === '9')!.affair_rate)}</Mono>，之後持平。
            </Side>
            <Side>
              <b style={{ color: C.ink }}>Mantel-Haenszel</b>：只和婚姻滿意度相同的人比，10 年以上的風險比 1974 <Mono color={C.ink}>{fx(r74.risk_ratio)} {ci(r74.low, r74.high)}</Mono>，1969 <Mono color={C.ink}>{fx(r69.risk_ratio)} {ci(r69.low, r69.high)}</Mono>。
            </Side>
            <Side>
              但結婚年數和年齡的相關係數 <Mono color={C.ink}>{fx(corr.fair_1974)}</Mono>（1974）、<Mono color={C.ink}>{fx(corr.aer_1969)}</Mono>（1969）：資料分不開「婚姻久」和「年紀大」。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const ChildrenPage: Page = () => {
  const rows = data.external.adjusted.filter((a) => a.comparison === 'children');
  const W = 1000;
  const x = log(0.7, 3, 360, W - 30);
  const ADJ: Record<string, string> = { none: '未調整', 'years married': '同結婚年數內比', age: '同年齡內比' };
  const p4 = data.external.claims.find((c) => c.claim_id === 'P4')!;
  const by = (k: string) => rows.filter((a) => a.adjusted_for === k).map((a) => fx(a.risk_ratio)).join('、');
  return (
    <Frame section="§5 舊問卷與分群" source="results/validation/external/adjusted_ratios.csv（Mantel-Haenszel，Greenland-Robins 95% CI）">
      <Head kicker="§5 分層調整 · Mantel-Haenszel" title="有小孩的人外遇反而較多，因為結婚比較久" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 60 }}>
          <svg width={W} height={560}>
            {[0.75, 1, 1.5, 2, 3].map((t) => (
              <g key={t}>
                <line x1={x(t)} x2={x(t)} y1={10} y2={500} stroke={t === 1 ? C.ink3 : C.grid} strokeWidth={t === 1 ? 2 : 1} />
                <text x={x(t)} y={528} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
              </g>
            ))}
            {[1969, 1974].map((survey, si) => (
              <g key={survey}>
                <text x={0} y={36 + si * 250} style={svgText(26, C.ink, F.serif)}>{survey}</text>
                {rows.filter((r) => r.survey === survey).map((r, i) => {
                  const y = 80 + si * 250 + i * 56;
                  return (
                    <g key={r.adjusted_for}>
                      <text x={20} y={y + 7} style={svgText(21, C.ink, F.sans)}>{ADJ[r.adjusted_for]}</text>
                      <line x1={x(Math.max(r.low, 0.7))} x2={x(Math.min(r.high, 3))} y1={y} y2={y} stroke={r.adjusted_for === 'years married' ? C.risk : C.ink2} strokeWidth={3} />
                      <circle cx={x(r.risk_ratio)} cy={y} r={8} fill={r.adjusted_for === 'none' ? C.paper : r.adjusted_for === 'years married' ? C.risk : C.ink2} stroke={r.adjusted_for === 'none' ? C.ink : 'none'} strokeWidth={2.5} />
                      <text x={W - 20} y={y + 7} textAnchor="end" style={svgText(19, C.ink)}>{fx(r.risk_ratio)}</text>
                    </g>
                  );
                })}
              </g>
            ))}
            <text x={(360 + W) / 2} y={556} textAnchor="middle" style={svgText(18, C.ink2, F.sans)}>風險比：有小孩 ÷ 沒有小孩（對數）</text>
          </svg>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 24, paddingTop: 10 }}>
            <Side>
              <b style={{ color: C.ink }}>Mantel-Haenszel</b>：先在每個結婚年數組內比有／沒有小孩，再把各組的結果加權平均。比較的是「結婚一樣久」的人。
            </Side>
            <Side>
              調整結婚年數後只剩 <Mono color={C.ink}>{by('years married')}</Mono>；調整年齡卻還有 <Mono color={C.ink}>{by('age')}</Mono> → 差距主要來自<Mark>結婚年數</Mark>。
            </Side>
            <Side>
              有小孩的 lift：GSS <Mono color={C.ink}>{fx(num(p4.gss_lift))}</Mono>、1969 <Mono color={C.ink}>{fx(num(p4.y1969_lift))}</Mono>、1974 <Mono color={C.ink}>{fx(num(p4.y1974_lift))}</Mono>，三份都大於 1；GSS 沒有結婚年數，無法做同樣的調整。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const KModesPage: Page = () => {
  const fair = data.clusters.fair_1974;
  const aer = data.clusters.aer_1969;
  const W = 820;
  const x = lin(2, 6, 80, W - 40);
  const y = lin(0.14, 0.235, 430, 20);
  const series = [
    { label: '1974（6,366 人）', rows: fair.k_selection, chosen: 4, color: C.ink, ari: fair.ari },
    { label: '1969（601 人）', rows: aer.k_selection, chosen: 2, color: C.ochre, ari: aer.ari },
  ];
  return (
    <Frame section="§5 舊問卷與分群" source="results/clustering/*_k_selection.csv · report.md（30 次 bootstrap）">
      <Head kicker="§5 分群 · K-Modes（E）" title="類別資料用 K-Modes 分群，k 用輪廓係數選" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: '760px 1fr', columnGap: 70 }}>
          <Table
            size={22}
            rowHeight={66}
            cols={[
              { label: '設定', width: 230, render: (r: [string, string]) => r[0] },
              { label: '', width: 530, render: (r) => r[1] },
            ]}
            rows={[
              ['特徵', '年齡、結婚年數、小孩、婚姻滿意度、虔誠度（外遇不參與分群）'],
              ['距離', 'Hamming：兩人有幾個欄位不同'],
              ['群中心', '每個欄位的眾數（mode）'],
              ['初始化', '20 次隨機起點，取成本最低'],
              ['選 k', 'k = 2–6，最小群 ≥ 5%，輪廓係數最高'],
              ['穩定度', '30 次 bootstrap 重新分群，算 ARI'],
            ]}
          />
          <div>
            <div style={{ marginBottom: 4 }}>
              {series.map((s) => <Key key={s.label} color={s.color} label={s.label} shape="line" />)}
            </div>
            <svg width={W} height={480}>
              {[0.15, 0.17, 0.19, 0.21, 0.23].map((t) => (
                <g key={t}>
                  <line x1={80} x2={W - 40} y1={y(t)} y2={y(t)} stroke={C.grid} />
                  <text x={70} y={y(t) + 6} textAnchor="end" style={svgText(16, C.ink3)}>{t.toFixed(2)}</text>
                </g>
              ))}
              {[2, 3, 4, 5, 6].map((k) => <text key={k} x={x(k)} y={460} textAnchor="middle" style={svgText(17, C.ink3)}>k = {k}</text>)}
              {series.map((s) => (
                <g key={s.label}>
                  <polyline points={s.rows.map((r) => `${x(r.k)},${y(r.silhouette)}`).join(' ')} fill="none" stroke={s.color} strokeWidth={3} />
                  {s.rows.map((r) => (
                    <circle key={r.k} cx={x(r.k)} cy={y(r.silhouette)} r={r.k === s.chosen ? 10 : 6} fill={r.k === s.chosen ? C.risk : s.color} />
                  ))}
                  {s.rows.filter((r) => r.k === s.chosen).map((r) => (
                    <text key={r.k} x={x(r.k) + 16} y={y(r.silhouette) - 12} style={svgText(19, C.ink)}>k={r.k}：{fx(r.silhouette, 3)}</text>
                  ))}
                </g>
              ))}
            </svg>
            <div style={{ fontSize: 21, color: C.ink2, lineHeight: 1.55 }}>
              輪廓係數只有 0.2 左右：群和群重疊很多。Bootstrap ARI 中位數 1974 <Mono color={C.ink}>{fx(fair.ari.median)}</Mono>、1969 <Mono color={C.ink}>{fx(aer.ari.median)}</Mono>（1 = 每次都分得一樣）。
            </div>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const CLUSTER_ZH: Record<string, string> = {
  'age_group=20_24': '20–24 歲', 'age_group=25_29': '25–29 歲', 'age_group=30_34': '30–34 歲', 'age_group=40_plus': '40 歲以上',
  'years_married_group=1_4_years': '婚齡 1–4 年', 'years_married_group=5_7_years': '婚齡 5–7 年',
  'years_married_group=over_10_years_oldest_child_12_17': '婚齡 10 年以上（長子 12–17 歲）',
  'years_married_group=over_10_years_oldest_child_18_plus': '婚齡 10 年以上（長子 18 歲以上）',
  'years_married_group=12_plus_years': '婚齡 12 年以上', 'years_married_group=1_2_years': '婚齡 1–2 年',
  'children_count_group=none': '沒有小孩', 'children_count_group=one': '1 個小孩', 'children_count_group=two': '2 個小孩',
  'children_count_group=three': '3 個小孩', 'has_children=yes': '有小孩', 'has_children=no': '沒有小孩',
  'marriage_happiness=happier_than_average': '婚姻比一般快樂',
};
const clusterLabel = (d: string) => d.split(',').map((s) => CLUSTER_ZH[s.trim()] ?? s.trim()).join('、');

const ClustersPage: Page = () => {
  const overall = (survey: string, sex: string) => data.surveys.find((s) => s.survey === survey && s.sex === sex)!.rate;
  const panels = [
    { title: '1974 Redbook · k = 4', c: data.clusters.fair_1974, base: overall('1974 Redbook', '女') },
    { title: '1969 Psychology Today · k = 2', c: data.clusters.aer_1969, base: overall('1969 Psychology Today', '全部') },
  ];
  const SW = 460;
  const x = lin(0, 0.5, 12, SW - 12);
  return (
    <Frame section="§5 舊問卷與分群" source="results/clustering/*_cluster_rates.csv（線 = Wilson 95% CI）">
      <Head kicker="§5 分群結果" title="分出來的其實是人生階段，新婚型外遇最少" />
      <Body>
        {panels.map((p) => (
          <div key={p.title} style={{ marginBottom: 26 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', borderBottom: `2.5px solid ${C.ink}`, paddingBottom: 6 }}>
              <span style={{ fontFamily: F.serif, fontSize: 28, fontWeight: 700 }}>{p.title}</span>
              <span style={{ fontFamily: F.mono, fontSize: 19, color: C.ink2 }}>χ² = {p.c.chi_square.value}（df {p.c.chi_square.df}），p = {pval(p.c.chi_square.p)}</span>
            </div>
            {p.c.rates.map((r) => {
              const lowest = r.affair_rate === Math.min(...p.c.rates.map((q) => q.affair_rate));
              return (
                <div key={r.cluster} style={{ display: 'grid', gridTemplateColumns: `70px 700px 140px ${SW + 20}px 1fr`, alignItems: 'center', height: 62, borderBottom: `1px solid ${C.grid}` }}>
                  <span style={{ fontFamily: F.mono, fontSize: 20, color: C.ochre }}>群 {r.cluster}</span>
                  <span style={{ fontSize: 21, fontWeight: lowest ? 700 : 400 }}>{clusterLabel(r.description)}</span>
                  <span style={{ fontFamily: F.mono, fontSize: 19, color: C.ink2, textAlign: 'right', paddingRight: 24 }}>{int(r.n)} 人</span>
                  <svg width={SW} height={62}>
                    {[0.1, 0.2, 0.3, 0.4].map((t) => <line key={t} x1={x(t)} x2={x(t)} y1={0} y2={62} stroke={C.grid} />)}
                    <line x1={x(p.base)} x2={x(p.base)} y1={0} y2={62} stroke={C.ochre} strokeDasharray="4 4" />
                    <line x1={x(r.rate_low)} x2={x(r.rate_high)} y1={31} y2={31} stroke={lowest ? C.protect : C.ink2} strokeWidth={3} />
                    <circle cx={x(r.affair_rate)} cy={31} r={8} fill={lowest ? C.protect : C.ink} />
                  </svg>
                  <span style={{ fontFamily: F.mono, fontSize: 24, fontWeight: 600, textAlign: 'right' }}>{pct(r.affair_rate)}</span>
                </div>
              );
            })}
            <div style={{ display: 'grid', gridTemplateColumns: `910px ${SW + 20}px 1fr` }}>
              <span />
              <svg width={SW} height={28}>
                {[0, 0.1, 0.2, 0.3, 0.4, 0.5].map((t) => <text key={t} x={x(t)} y={20} textAnchor="middle" style={svgText(15, C.ink3)}>{t * 100}%</text>)}
              </svg>
              <span style={{ fontSize: 17, color: C.ochre, textAlign: 'right' }}>虛線 = 全問卷 {pct(p.base)}</span>
            </div>
          </div>
        ))}
      </Body>
    </Frame>
  );
};

const ClusterCheckPage: Page = () => {
  const within = data.clusters.fair_1974.within_years;
  const W = 900;
  const xs = (i: number) => 90 + i * ((W - 140) / (within.length - 1));
  const y = lin(0, 0.55, 420, 20);
  const YM: Record<string, string> = { under_1_year: '<1', '1_4_years': '1–4', '5_7_years': '5–7', '8_10_years': '8–10', over_10_years_oldest_child_under_12: '10+ a', over_10_years_oldest_child_12_17: '10+ b', over_10_years_oldest_child_18_plus: '10+ c' };
  const checks = data.clusters.checks;
  const lowest = within.map((w, i) => ({ i, v: w.mean_lowest, n: w.size_lowest })).filter((p) => p.v !== null && p.n !== null && num(p.n) > 0);
  const others = within.map((w, i) => ({ i, v: w.mean_others })).filter((p) => p.v !== null);
  return (
    <Frame section="§5 舊問卷與分群" source="results/clustering_checks/report.md · *_within_years_married.csv · *_lca_selection.csv">
      <Head kicker="§5 分群的檢查 · MH 與 LCA" title={`新婚型的勝算比：未調整 ${fx(checks[0]['Crude odds ratio'])}／${fx(checks[1]['Crude odds ratio'])}，同婚齡內 ${fx(checks[0]['Odds ratio within years-married groups'])}／${fx(checks[1]['Odds ratio within years-married groups'])}`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 60 }}>
          <div>
            <div style={{ marginBottom: 4 }}>
              <Key color={C.protect} label="新婚型（群 1）" />
              <Key color={C.ink} label="其他三群" />
            </div>
            <svg width={W} height={470}>
              {[0, 0.1, 0.2, 0.3, 0.4, 0.5].map((t) => (
                <g key={t}>
                  <line x1={70} x2={W - 30} y1={y(t)} y2={y(t)} stroke={C.grid} />
                  <text x={60} y={y(t) + 6} textAnchor="end" style={svgText(16, C.ink3)}>{t * 100}%</text>
                </g>
              ))}
              {within.map((w, i) => <text key={w.years_married_group} x={xs(i)} y={450} textAnchor="middle" style={svgText(16, C.ink3)}>{YM[w.years_married_group]}</text>)}
              <polyline points={others.map((p) => `${xs(p.i)},${y(num(p.v))}`).join(' ')} fill="none" stroke={C.ink} strokeWidth={3} />
              {others.map((p) => <circle key={p.i} cx={xs(p.i)} cy={y(num(p.v))} r={6} fill={C.ink} />)}
              <polyline points={lowest.map((p) => `${xs(p.i)},${y(num(p.v))}`).join(' ')} fill="none" stroke={C.protect} strokeWidth={3} />
              {lowest.map((p) => <circle key={p.i} cx={xs(p.i)} cy={y(num(p.v))} r={Math.min(4 + Math.sqrt(num(p.n)) / 5, 12)} fill={C.protect} fillOpacity={0.85} />)}
            </svg>
            <div style={{ fontSize: 19, color: C.ink3 }}>1974，橫軸是婚齡組（10+ a/b/c = 長子未滿 12、12–17、18 歲以上）；點越大人數越多。</div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            <Table
              size={21}
              rowHeight={54}
              cols={[
                { label: '', width: 250, render: (r: [string, ReactNode, ReactNode]) => r[0] },
                { label: '1974', width: 150, align: 'right', mono: true, render: (r) => r[1] },
                { label: '1969', width: 150, align: 'right', mono: true, render: (r) => r[2] },
              ]}
              rows={[
                ['未調整勝算比', fx(checks[0]['Crude odds ratio']), fx(checks[1]['Crude odds ratio'])],
                ['MH 勝算比（同婚齡）', fx(checks[0]['Odds ratio within years-married groups']), fx(checks[1]['Odds ratio within years-married groups'])],
                ['分群的 LR 檢定 p', pval(checks[0].p), pval(checks[1].p)],
                ['LCA 類別數（BIC）', String(data.clusters.fair_1974.lca.reduce((a, b) => (b.bic < a.bic ? b : a)).k), String(data.clusters.aer_1969.lca.reduce((a, b) => (b.bic < a.bic ? b : a)).k)],
                ['LCA 與 K-Modes 的 ARI', fx(data.clusters.fair_1974.lca_ari), fx(data.clusters.aer_1969.lca_ari)],
              ]}
            />
            <Side>
              LR 檢定：已知婚齡後，再加分群變數能不能改善邏輯斯迴歸。1974 的 p = {pval(checks[0].p)}（樣本大，仍有一點改善）；1969 的 p = {pval(checks[1].p)}。換成模型式的 LCA，和 K-Modes 的 ARI 只有 <Mono color={C.ink}>{fx(data.clusters.fair_1974.lca_ari)}</Mono>、<Mono color={C.ink}>{fx(data.clusters.aer_1969.lca_ari)}</Mono>（1 = 完全相同）。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- §6 models

const OR_ROWS: [string, string, string][] = [
  ['marriage_happiness', '不太快樂', '婚姻不太快樂（對照：很快樂）'],
  ['marriage_happiness', '還算快樂', '婚姻還算快樂'],
  ['age_group', '60歲以上', '60 歲以上（對照：29 歲以下）'],
  ['sex', '男', '男性（對照：女性）'],
  ['religiosity_3', '低(幾乎不去教堂)', '幾乎不去教堂（對照：每週）'],
  ['children_3', '3個以上', '3 個以上小孩（對照：沒有）'],
  ['life_happiness', '不太快樂', '生活不太快樂'],
  ['race', '黑人', '黑人（對照：白人）'],
  ['religion', '無宗教', '無宗教（對照：基督新教）'],
  ['work_status', '持家', '持家（對照：全職）'],
  ['income_3', '無收入或未回答', '無收入或未答（對照：低收入）'],
  ['era', '2010年後', '2010 年後（對照：1990 年代）'],
];

const LogitPage: Page = () => {
  const W = 1100;
  const x = log(0.4, 5, 470, W - 110);
  const s = data.models.summary;
  const or = (col: string, level: string) => data.models.odds_ratios.find((r) => r.column === col && r.level === level)!;
  const noReligion = or('religion', '無宗教');
  const homemaker = or('work_status', '持家');
  const terms = new Set(data.models.odds_ratios.map((r) => r.column)).size;
  return (
    <Frame section="§6 多變量模型（D）" source="results/models/odds_ratios.csv（statsmodels Logit，Wald 95% CI）">
      <Head kicker="§6 邏輯斯迴歸 · 所有條件一起放進模型" title={`控制其他 ${terms - 1} 個條件後，婚姻不太快樂的勝算比仍有 ${fx(or('marriage_happiness', '不太快樂').adjusted_or)}`} />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 56 }}>
          <div>
            <div style={{ marginBottom: 4 }}>
              <Key color={C.ink2} label="只看這個條件（未調整）" hollow />
              <Key color={C.ink} label="控制其他條件後" />
            </div>
            <svg width={W} height={640}>
              {[0.5, 1, 2, 3, 4].map((t) => (
                <g key={t}>
                  <line x1={x(t)} x2={x(t)} y1={6} y2={604} stroke={t === 1 ? C.ink3 : C.grid} strokeWidth={t === 1 ? 2 : 1} />
                  <text x={x(t)} y={630} textAnchor="middle" style={svgText(17, C.ink3)}>{t}</text>
                </g>
              ))}
              {OR_ROWS.map(([col, level, label], i) => {
                const o = data.models.odds_ratios.find((r) => r.column === col && r.level === level)!;
                const y = 26 + i * 49;
                const sig = o.adjusted_low > 1 || o.adjusted_high < 1;
                const color = !sig ? C.ink3 : o.adjusted_or > 1 ? C.risk : C.protect;
                return (
                  <g key={label}>
                    <text x={0} y={y + 7} style={svgText(20, C.ink, F.sans)}>{label}</text>
                    <circle cx={x(o.crude_or)} cy={y} r={7} fill={C.paper} stroke={C.ink2} strokeWidth={2} />
                    <line x1={x(o.adjusted_low)} x2={x(o.adjusted_high)} y1={y} y2={y} stroke={color} strokeWidth={3} />
                    <circle cx={x(o.adjusted_or)} cy={y} r={8} fill={color} />
                    <text x={W - 6} y={y + 7} textAnchor="end" style={svgText(18, C.ink)}>{fx(o.adjusted_or)}</text>
                  </g>
                );
              })}
            </svg>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 24, paddingTop: 30 }}>
            <Side>
              樣本：目前已婚、各條件都有回答的 <Mono color={C.ink}>{int(s.n)}</Mono> 人（外遇 {pct(s.rate)}），<Mono color={C.ink}>{terms}</Mono> 個條件一起放進模型；McFadden pseudo R² <Mono color={C.ink}>{fx(s.pseudo_r2, 3)}</Mono>。
            </Side>
            <Side>
              <b style={{ color: C.ink }}>消失的</b>：無宗教 <Mono color={C.ink}>{fx(noReligion.crude_or)} → {fx(noReligion.adjusted_or)}</Mono>、持家 <Mono color={C.ink}>{fx(homemaker.crude_or)} → {fx(homemaker.adjusted_or)}</Mono>——前者被上教堂頻率解釋，後者被性別解釋。
            </Side>
            <Side>
              <b style={{ color: C.ink }}>沒放進來的</b>：曾離婚、外遇態度——它們可能是外遇的結果。灰色 = CI 含 1。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

const AucPage: Page = () => {
  const auc = data.models.auc;
  const W = 860;
  const x = lin(0.5, 0.8, 300, W - 30);
  const MODEL: Record<string, string> = { logistic: '邏輯斯迴歸', tree: '決策樹', forest: '隨機森林', boosting: '梯度提升' };
  const rows = [
    ...auc.filter((a) => a.feature_set === 'with_divorce_attitude').map((a) => ({ ...a, group: '加上離婚與態度' })),
    ...auc.filter((a) => a.feature_set === 'background').map((a) => ({ ...a, group: '背景與婚姻條件' })),
    ...auc.filter((a) => a.feature_set === 'marriage_only').map((a) => ({ ...a, group: '只用婚姻快樂' })),
  ];
  const imp = data.models.importance.filter((i) => i.feature_set === 'with_divorce_attitude' && i.model === 'logistic').sort((a, b) => b.auc_drop - a.auc_drop).slice(0, 6);
  const IMP: Record<string, string> = { ever_divorced: '曾離婚', attitude: '外遇態度', sex: '性別', marriage_happiness: '婚姻快樂', children_3: '小孩數', income_3: '收入', age_group: '年齡', era: '年代' };
  const ix = lin(0, 0.06, 0, 330);
  return (
    <Frame section="§6 多變量模型（D）" source="results/models/model_auc.csv · permutation_importance.csv（探索組訓練、驗證組評分）">
      <Head kicker="§6 分類模型 · 預測個人" title="四種分類器的 AUC 都在 0.63–0.72，複雜模型沒有比較好" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: `${W}px 1fr`, columnGap: 60 }}>
          <div>
            <div style={{ fontSize: 21, color: C.ink3, marginBottom: 6 }}>驗證組 ROC AUC（線 = 1,000 次 paired bootstrap 95% CI）</div>
            <svg width={W} height={560}>
              {[0.5, 0.6, 0.7, 0.8].map((t) => (
                <g key={t}>
                  <line x1={x(t)} x2={x(t)} y1={6} y2={520} stroke={t === 0.5 ? C.ink3 : C.grid} />
                  <text x={x(t)} y={546} textAnchor="middle" style={svgText(17, C.ink3)}>{t.toFixed(1)}</text>
                </g>
              ))}
              {rows.map((r, i) => {
                const gi = r.group === '加上離婚與態度' ? 0 : r.group === '背景與婚姻條件' ? 1 : 2;
                const y = 30 + i * 52 + gi * 14;
                const color = gi === 0 ? C.ochre : gi === 1 ? C.ink : C.ink3;
                return (
                  <g key={`${r.feature_set}${r.model}`}>
                    {(i === 0 || rows[i - 1].group !== r.group) && <text x={0} y={y - 2} style={svgText(15, C.ink3, F.sans)}>{r.group}</text>}
                    <text x={20} y={y + 22} style={svgText(20, C.ink, F.sans)}>{MODEL[r.model]}</text>
                    <line x1={x(r.auc_low)} x2={x(r.auc_high)} y1={y + 15} y2={y + 15} stroke={color} strokeWidth={3} strokeOpacity={0.6} />
                    <circle cx={x(r.auc)} cy={y + 15} r={8} fill={color} />
                    <text x={W - 20} y={y + 22} textAnchor="end" style={svgText(18, C.ink)}>{fx(r.auc, 3)}</text>
                  </g>
                );
              })}
            </svg>
          </div>
          <div>
            <div style={{ fontSize: 23, fontWeight: 600, borderBottom: `1.5px solid ${C.ink}`, paddingBottom: 6 }}>Permutation importance（AUC 下降）</div>
            <svg width={560} height={330}>
              {imp.map((m, i) => (
                <g key={m.column}>
                  <text x={0} y={40 + i * 50} style={svgText(20, C.ink, F.sans)}>{IMP[m.column] ?? m.column}</text>
                  <rect x={130} y={20 + i * 50} width={ix(m.auc_drop)} height={28} fill={i < 2 ? C.ochre : C.ink} />
                  <text x={140 + ix(m.auc_drop)} y={41 + i * 50} style={svgText(19, C.ink)}>{fx(m.auc_drop, 3)}</text>
                </g>
              ))}
            </svg>
            <Side style={{ marginTop: 6 }}>
              邏輯斯迴歸、打亂一欄 20 次。預測力最高的兩欄（赭色）正好是可能「倒果為因」的變數。設定：LR L2 C=1 · 樹深 4 · RF 300 棵 · HistGB 預設。
            </Side>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- §7 conclusions

const MatrixPage: Page = () => {
  const f = (col: string, cat: string) => data.factors.find((r) => r.column === col && r.category === cat && r.sex === '全部')!.rate;
  const or = (col: string, level: string) => data.models.odds_ratios.find((r) => r.column === col && r.level === level)!;
  const claim = (id: string) => data.external.claims.find((c) => c.claim_id === id)!;
  const rank = (col: string) => {
    const i = data.tree.importance.findIndex((r) => r.Column === col);
    return i < 0 ? '沒用到' : `第 ${i + 1}（${fx(data.tree.importance[i].Importance, 3)}）`;
  };
  const withItem = (item: string) => {
    const rs = mined.filter((r) => r.antecedent.split(' & ').includes(item));
    const risk = rs.filter((r) => r.direction === 'risk').length;
    const pass = rs.filter((r) => r.holdout_status === 'pass').length;
    return `${rs.length} 條（風險 ${risk}），${pass} 條 CI 在宣稱側`;
  };
  const menRisk = data.within_sex.filter((r) => r.sex === '男').length;
  const cRisk = data.rules.filter((r) => r.source === 'C' && r.direction === 'risk').length;
  const adj = (comparison: string, by: string) => data.external.adjusted.filter((a) => a.comparison === comparison && a.adjusted_for === by).map((a) => fx(a.risk_ratio)).join(' / ');
  const p6 = claim('P6');
  const p1 = claim('P1');
  const p1Note = num(p1.y1969_lift_low) < 1 && num(p1.y1969_lift_high) > 1 ? '（CI 含 1）' : '';
  const rows: [string, string, string, string, string, string][] = [
    ['婚姻不太快樂', `${pct(f('marriage_happiness', '不太快樂'))} vs ${pct(f('marriage_happiness', '很快樂'))}`, withItem('marriage_happiness=不太快樂'), rank('marriage_happiness'), fx(or('marriage_happiness', '不太快樂').adjusted_or), `${fx(num(claim('P2').y1969_lift))} / ${fx(num(claim('P2').y1974_lift))}`],
    ['男性', `${pct(data.gss.men.rate)} vs ${pct(data.gss.women.rate)}`, `C 的 ${cRisk} 條風險規則有 ${menRisk} 條含男性`, rank('sex'), fx(or('sex', '男').adjusted_or), `1969：${fx(num(p1.y1969_lift))}${p1Note}`],
    ['很少上教堂', `${pct(f('religiosity_3', '低(幾乎不去教堂)'))} vs ${pct(f('religiosity_3', '高(幾乎每週去)'))}`, withItem('religiosity_3=低(幾乎不去教堂)'), rank('religiosity_3'), `${fx(or('religiosity_3', '低(幾乎不去教堂)').adjusted_or)}；無宗教 ${fx(or('religion', '無宗教').adjusted_or)}`, `不虔誠 ${fx(num(p6.y1969_lift))} / ${fx(num(p6.y1974_lift))}`],
    ['3 個以上小孩', `${pct(f('children_3', '3個以上'))} vs ${pct(f('children_3', '沒有'))}`, withItem('children_3=3個以上'), rank('children_3'), fx(or('children_3', '3個以上').adjusted_or), `有小孩，同婚齡：${adj('children', 'years married')}`],
    ['曾離婚', `${pct(f('ever_divorced', '是'))} vs ${pct(f('ever_divorced', '否'))}`, 'E 刻意不用', rank('ever_divorced'), '未放入', '—'],
    ['外遇態度不是「總是錯」', `${pct(f('attitude', '有時錯'))} vs ${pct(f('attitude', '總是錯'))}`, 'E 刻意不用', rank('attitude'), '未放入', '—'],
    ['結婚 10 年以上', 'GSS 沒有', '—', '—', '—', `${fx(num(claim('Y1').y1969_lift))} / ${fx(num(claim('Y1').y1974_lift))}`],
  ];
  return (
    <Frame section="§7 結論" source="彙整 results/final、results/validation、results/models">
      <Head kicker="§7 方法之間的一致性" title="同一個條件，各種方法給的數字" />
      <Body>
        <Table
          size={20}
          rowHeight={80}
          headSize={18}
          cols={[
            { label: '條件', width: 260, render: (r: [string, string, string, string, string, string]) => <b style={{ fontSize: 22 }}>{r[0]}</b> },
            { label: 'GSS 比例（有 vs 對照）', width: 250, mono: true, render: (r) => r[1] },
            { label: '含此條件的 C、E 規則', width: 420, render: (r) => r[2] },
            { label: '決策樹重要性', width: 190, render: (r) => r[3] },
            { label: '調整後勝算比', width: 250, mono: true, render: (r) => r[4] },
            { label: '1969 / 1974 lift', width: 310, mono: true, render: (r) => r[5] },
          ]}
          rows={rows}
        />
      </Body>
    </Frame>
  );
};

const FindingsPage: Page = () => {
  const closer = mined.filter((r) => r.closer_to_1).length;
  const retained = median(mined.map((r) => num(r.retained)));
  const bestBg = Math.max(...data.models.auc.filter((a) => a.feature_set === 'background').map((a) => a.auc));
  const claim = (id: string) => data.external.claims.find((c) => c.claim_id === id)!;
  const or = (col: string, level: string) => data.models.odds_ratios.find((r) => r.column === col && r.level === level)!.adjusted_or;
  const p1 = rule('P1');
  const singles = data.e.contrast.singles.length;
  const kids = (by: string) => data.external.adjusted.filter((a) => a.comparison === 'children' && a.adjusted_for === by).map((a) => fx(a.risk_ratio)).join(' / ');
  const kidsCrude = kids('none');
  const kidsYears = kids('years married');
  const y74 = data.external.groups.filter((g) => g.table === 'years_married' && g.survey === 1974);
  const items2: [string, ReactNode][] = [
    ['婚姻不快樂最強，也最一致', <>三份問卷的 lift <Mono>{fx(num(claim('P2').gss_lift))} / {fx(num(claim('P2').y1969_lift))} / {fx(num(claim('P2').y1974_lift))}</Mono>；控制其他條件後勝算比 <Mono>{fx(or('marriage_happiness', '不太快樂'))}</Mono>。</>],
    ['男女的條件作用大多相同', <>{singles} 個單一條件中 {singles - data.e.contrast.singles_significant} 個沒差別；男性回報較多（勝算比 <Mono>{fx(or('sex', '男'))}</Mono>），lift 三個年代 <Mono>{fx(num(p1.era_1990s_lift))} → {fx(num(p1.era_2000s_lift))} → {fx(num(p1.era_2010s_lift))}</Mono>。</>],
    ['重要的是上教堂頻率，不是宗教身分', <>幾乎不去教堂 <Mono>{fx(or('religiosity_3', '低(幾乎不去教堂)'))}</Mono>；無宗教調整後 <Mono>{fx(or('religion', '無宗教'))}</Mono>（CI 含 1）。</>],
    ['有小孩的人外遇比例沒有比較低', <>GSS lift <Mono>{fx(num(claim('P4').gss_lift))}</Mono>；舊問卷有小孩反而高（<Mono>{kidsCrude}</Mono>），同婚齡比只剩 <Mono>{kidsYears}</Mono>。</>],
    ['結婚年數：前幾年上升，之後持平', <>1974 從第一年 <Mono>{pct(y74[0].affair_rate, 0)}</Mono> 升到第 9 年 <Mono>{pct(y74.find((g) => g.row === '9')!.affair_rate, 0)}</Mono>；但和年齡的相關係數 <Mono>{fx(data.external.years_age_correlation.fair_1974)}</Mono>。</>],
    ['挑出來的規則會縮水', <>{mined.length} 條中 {closer} 條往 1 靠近，中位數保留 <Mono>{pct(retained, 0)}</Mono>：要引用驗證組的數字。</>],
    ['群體差異不等於能預測個人', <>只用背景條件，最好的 AUC <Mono>{fx(bestBg)}</Mono>。</>],
  ];
  return (
    <Frame section="§7 結論" source="本報告各頁">
      <Head kicker="§7 結論" title="七個發現" />
      <Body>
        <div style={{ borderTop: `2.5px solid ${C.ink}`, borderBottom: `2.5px solid ${C.ink}` }}>
          {items2.map(([t, d], i) => (
            <div key={t} style={{ display: 'grid', gridTemplateColumns: '64px 560px 1fr', alignItems: 'baseline', padding: '15px 0', borderTop: i ? `1px solid ${C.grid}` : undefined }}>
              <span style={{ fontFamily: F.serif, fontSize: 36, fontWeight: 700, color: C.ochre }}>{i + 1}</span>
              <span style={{ fontFamily: F.serif, fontSize: 29, fontWeight: 700 }}>{t}</span>
              <span style={{ fontSize: 24, lineHeight: 1.5, color: C.ink2 }}>{d}</span>
            </div>
          ))}
        </div>
      </Body>
    </Frame>
  );
};

const LimitsPage: Page = () => {
  const size = (survey: string) => data.surveys.find((r) => r.survey === survey && (r.sex === '全部' || survey === '1974 Redbook'))!.n;
  const mainChecks = data.checks.filter((c) => c.source !== 'tree');
  const sum = (key: 'rules' | 'weighted_ci_claimed_side' | 'holdout_claimed_side') => mainChecks.reduce((t, c) => t + c[key], 0);
  const miss = (col: string) => data.gss.missing.find((m) => m.column === col)!;
  const mh = miss('marriage_happiness');
  const list: [string, ReactNode][] = [
    ['樣本', <>1969（<Mono>{int(size('1969 Psychology Today'))}</Mono> 人）、1974（<Mono>{int(size('1974 Redbook'))}</Mono> 位女性）是自願回覆的雜誌讀者；GSS（<Mono>{int(size('GSS 1991-2022'))}</Mono> 人）是美國資料。都不能直接套到台灣。</>],
    ['自陳', '外遇可能少報，少報程度可能因性別、年代、訪問方式而不同。'],
    ['問法', '一生、過去一年、外遇時間：只能比方向和 lift，不能比比例高低。'],
    ['定義', 'GSS 的外遇是 EVSTRAY 題，只算性關係，不含情感外遇；開放式婚姻也會答「是」。'],
    ['時間順序', '外遇算一生，快樂、收入、工作是現在：「不快樂」也可能是外遇之後的結果。'],
    ['暴露時間', '年紀越大、結婚越久，可能外遇的時間越長。'],
    ['缺失', <>婚姻快樂度 <Mono>{pct(mh.share, 0)}</Mono> 空白（多半是沒結婚的人沒被問），空白者外遇 <Mono>{pct(mh.rate_missing)}</Mono> vs 有答 <Mono>{pct(mh.rate_present)}</Mono>。</>],
    ['多重比較', <>C 掃過 <Mono>{int(data.c.funnel[0]['Remaining Patterns'])}</Mono> 個項目集、E 檢定 <Mono>{int(data.e.funnel.candidates)}</Mono> 條；驗證組仍有 <Mono>{sum('rules') - sum('holdout_claimed_side')}</Mono> 條方向相反。</>],
    ['加權', <>主要分析不加權；GSS 權重下 <Mono>{sum('weighted_ci_claimed_side')}/{sum('rules')}</Mono> 條規則的 CI 仍在宣稱一側。</>],
    ['模型', <>邏輯斯迴歸假設效果可相加、沒有交互作用；McFadden pseudo R² 只有 <Mono>{fx(data.models.summary.pseudo_r2, 3)}</Mono>。</>],
  ];
  return (
    <Frame section="§7 結論" source="README.md「限制」 · results/final/check_summary.csv">
      <Head kicker="§7 限制" title="這些數字不能怎麼讀" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: 64, rowGap: 0 }}>
          {list.map(([t, d]) => (
            <div key={t} style={{ borderTop: `1px solid ${C.rule}`, padding: '15px 0', display: 'grid', gridTemplateColumns: '150px 1fr', columnGap: 18 }}>
              <span style={{ fontFamily: F.serif, fontSize: 28, fontWeight: 700 }}>{t}</span>
              <span style={{ fontSize: 23, lineHeight: 1.55, color: C.ink2 }}>{d}</span>
            </div>
          ))}
        </div>
      </Body>
    </Frame>
  );
};

const EthicsPage: Page = () => {
  const best = data.models.auc.reduce((a, b) => (b.auc > a.auc ? b : a));
  const top = data.rules.reduce((a, b) => (num(b.holdout_confidence) > num(a.holdout_confidence) ? b : a));
  const list: [string, ReactNode][] = [
    ['不替群體貼標籤', '性別、種族、宗教的差異反映社會處境和回答習慣，不是天性。說「這份問卷中某群體回報的比例較高」，不說「某種人比較會外遇」。'],
    ['不用來判斷個人', <>最好的 AUC 只有 <Mono>{fx(best.auc)}</Mono>；比例最高的規則（{top.rule_id}）在驗證組也只有 <Mono>{pct(top.holdout_confidence, 0)}</Mono> 外遇，多數人沒有。不能拿來評估伴侶、員工，或做徵信、保險。</>],
    ['隱私', '三份都是公開、去識別化的資料；沒有串接其他資料，也不對不到 30 人的群體下結論。'],
    ['誠實呈現不確定性', '每個比例都附人數和信賴區間；驗證組 CI 沒落在宣稱一側的規則照樣列出（附錄灰字）。'],
  ];
  return (
    <Frame section="§7 結論" source="README.md「倫理」">
      <Head kicker="§7 倫理" title="敏感題目，結果要怎麼用" />
      <Body>
        {list.map(([t, d], i) => (
          <div key={t} style={{ display: 'grid', gridTemplateColumns: '80px 380px 1fr', alignItems: 'baseline', padding: '24px 0', borderTop: i ? `1px solid ${C.rule}` : `2.5px solid ${C.ink}`, borderBottom: i === list.length - 1 ? `2.5px solid ${C.ink}` : undefined }}>
            <span style={{ fontFamily: F.serif, fontSize: 40, fontWeight: 700, color: C.ochre }}>{i + 1}</span>
            <span style={{ fontFamily: F.serif, fontSize: 32, fontWeight: 700 }}>{t}</span>
            <span style={{ fontSize: 25, lineHeight: 1.6, color: C.ink2 }}>{d}</span>
          </div>
        ))}
      </Body>
    </Frame>
  );
};

const ClosingPage: Page = () => {
  const roles: [string, string][] = [
    ['A', '資料來源、變數定義、資料品質、1969／1974 前處理與 EDA'],
    ['B', '各條件的男女比例、四個常見說法'],
    ['C', '全體樣本的規則：Apriori、FP-Growth、Subgroup Discovery'],
    ['D', '切分與驗證、決策樹、外部驗證、多變量模型、彙整'],
    ['E', '男女分開的規則、對比集、交互作用、K-Modes 分群'],
    ['F', '簡報與期末報告'],
  ];
  return (
    <Frame section="§7 結論" source="github.com/lyf28/data-mining-infidelity-analysis">
      <Head kicker="分工與重現" title="謝謝，歡迎提問" />
      <Body>
        <div style={{ display: 'grid', gridTemplateColumns: '880px 1fr', columnGap: 70 }}>
          <div style={{ borderTop: `2.5px solid ${C.ink}`, borderBottom: `2.5px solid ${C.ink}` }}>
            {roles.map(([k, d], i) => (
              <div key={k} style={{ display: 'grid', gridTemplateColumns: '70px 1fr', alignItems: 'baseline', padding: '14px 0', borderTop: i ? `1px solid ${C.grid}` : undefined }}>
                <span style={{ fontFamily: F.serif, fontSize: 34, fontWeight: 700, color: C.ochre }}>{k}</span>
                <span style={{ fontSize: 24, lineHeight: 1.5 }}>{d}</span>
              </div>
            ))}
          </div>
          <div>
            <div style={{ fontSize: 23, color: C.ink3, marginBottom: 12 }}>每個數字都能用腳本重跑</div>
            <div style={{ fontFamily: F.mono, fontSize: 21, lineHeight: 1.85, background: C.paper2, padding: '20px 26px', borderLeft: `3px solid ${C.ink}` }}>
              python scripts/validate_rules.py<br />
              python scripts/external_validation.py<br />
              python scripts/model_comparison.py<br />
              python scripts/final_report.py<br />
              python scripts/presentation_data.py<br />
              python -m pytest
            </div>
            <div style={{ fontSize: 22, color: C.ink2, lineHeight: 1.6, marginTop: 20 }}>
              這份簡報的圖表都由 <Mono color={C.ink}>presentation_data.py</Mono> 從 <Mono color={C.ink}>results/</Mono> 產生的資料畫出。
            </div>
          </div>
        </div>
      </Body>
    </Frame>
  );
};

// ---------------------------------------------------------------- appendix

const HoldoutLift = ({ r }: { r: Rule }) => {
  const ok = r.holdout_status === 'pass';
  return (
    <span style={{ color: ok ? C.ink : C.ink3 }}>
      <b style={{ color: ok ? dirColor(r.direction) : C.ink3 }}>{fx(r.holdout_lift)}</b> {ci(r.holdout_lift_low, r.holdout_lift_high)}
    </span>
  );
};

const APPENDIX_NOTE = '彩色粗體 = 驗證組 CI 整段在宣稱一側；灰色 = 沒有';

const AllCRules = ({ part }: { part: 0 | 1 }) => {
  const list = data.rules.filter((r) => r.source === 'C');
  const rows = part === 0 ? list.slice(0, 24) : list.slice(24);
  return (
    <Table
      size={17}
      rowHeight={28}
      headSize={16}
      cols={[
        { label: 'ID', width: 70, mono: true, render: (r: Rule) => <span style={{ color: C.ochre }}>{r.rule_id}</span> },
        { label: '規則', width: 700, render: (r) => <RuleText text={r.antecedent} size={15} arrow={false} /> },
        { label: '族群', width: 90, render: (r) => popPhrase(r.population) },
        { label: '探索 n', width: 90, align: 'right', mono: true, render: (r) => int(r.discovery_n) },
        { label: 'conf.', width: 90, align: 'right', mono: true, render: (r) => pct(r.discovery_confidence) },
        { label: 'lift', width: 80, align: 'right', mono: true, render: (r) => fx(r.discovery_lift) },
        { label: '驗證 n', width: 90, align: 'right', mono: true, render: (r) => int(r.holdout_n) },
        { label: '驗證 lift [95% CI]', width: 240, align: 'right', mono: true, render: (r) => <HoldoutLift r={r} /> },
        { label: 'q', width: 100, align: 'right', mono: true, render: (r) => (num(r.holdout_q) < 0.001 ? '<0.001' : fx(num(r.holdout_q), 3)) },
        { label: '年代', width: 90, align: 'center', mono: true, render: (r) => (r.eras_status === 'pass' ? '✓' : '·') },
      ]}
      rows={rows}
    />
  );
};

const cPart = (part: 0 | 1) => {
  const list = data.rules.filter((r) => r.source === 'C');
  const rows = part === 0 ? list.slice(0, 24) : list.slice(24);
  const risk = rows.filter((r) => r.direction === 'risk').length;
  const prot = rows.length - risk;
  const pass = rows.filter((r) => r.holdout_status === 'pass').length;
  const span = `${rows[0].rule_id}–${rows[rows.length - 1].rule_id}`;
  const kinds = [risk ? `風險 ${risk} 條` : '', prot ? `保護 ${prot} 條` : ''].filter(Boolean).join('、');
  return { title: `${span}：${kinds}，${pass} 條 CI 在宣稱一側` };
};

const AppendixC1: Page = () => {
  const t = cPart(0);
  return (
    <Frame section="附錄" source={`${APPENDIX_NOTE} · results/final/rule_metrics.csv`}>
      <Head kicker="附錄 A · C 的規則（1／2）" title={t.title} />
      <Body top={BODY - 8}><AllCRules part={0} /></Body>
    </Frame>
  );
};

const AppendixC2: Page = () => {
  const t = cPart(1);
  return (
    <Frame section="附錄" source={`${APPENDIX_NOTE} · results/final/rule_metrics.csv`}>
      <Head kicker="附錄 A · C 的規則（2／2）" title={t.title} />
      <Body top={BODY - 8}><AllCRules part={1} /></Body>
    </Frame>
  );
};

const AppendixE: Page = () => {
  const sel = data.e.selected;
  return (
    <Frame section="附錄" source={`${APPENDIX_NOTE} · results/rules_by_sex/selected_rules.csv`}>
      <Head kicker="附錄 B · E 的規則（男女分開）" title={`探索組指標與驗證組結果：${sel.filter((s) => rule(s.rule_id).holdout_status === 'pass').length} 條 CI 在宣稱一側`} />
      <Body top={BODY - 8}>
        <Table
          size={17}
          rowHeight={32}
          headSize={16}
          cols={[
            { label: 'ID', width: 90, mono: true, render: (s: (typeof sel)[number]) => <span style={{ color: C.ochre }}>{s.rule_id}</span> },
            { label: '族群', width: 110, render: (s) => (s.sex === '男' ? '已婚男性' : '已婚女性') },
            { label: '規則', width: 520, render: (s) => <RuleText text={s.antecedent} size={15} arrow={false} /> },
            { label: '類型', width: 100, render: (s) => KIND_ZH[s.kind] },
            { label: '探索 n', width: 90, align: 'right', mono: true, render: (s) => s.n },
            { label: 'support', width: 100, align: 'right', mono: true, render: (s) => pct(s.support, 2) },
            { label: 'conf.', width: 90, align: 'right', mono: true, render: (s) => pct(s.confidence) },
            { label: 'lift', width: 80, align: 'right', mono: true, render: (s) => fx(s.lift) },
            { label: '驗證 lift [95% CI]', width: 250, align: 'right', mono: true, render: (s) => <HoldoutLift r={rule(s.rule_id)} /> },
            { label: 'q', width: 100, align: 'right', mono: true, render: (s) => { const q = num(rule(s.rule_id).holdout_q); return q < 0.001 ? '<0.001' : fx(q, 3); } },
            { label: 'bootstrap', width: 110, align: 'right', mono: true, render: (s) => { const b = data.e.robustness.find((r) => r.rule_id === s.rule_id); return b ? pct(b.boot_pass, 0) : '—'; } },
          ]}
          rows={sel}
        />
      </Body>
    </Frame>
  );
};

const AppendixParams: Page = () => {
  const rows: [string, string, string, string][] = [
    ['切分', 'D', '分層雜湊', `年份×性別×外遇 ${data.gss.strata} 層 · SHA-256 · 30% 驗證`],
    ['Apriori / FP-Growth', 'C', 'mlxtend apriori / fpgrowth', '≥ 100 人 · 長度 2–6 · lift ≥ 1.5 / ≤ 0.7'],
    ['Subgroup Discovery', 'C', 'pysubgroup beam search · WRAcc', 'beam 500 · 每方向 200 個 · ≥ 100 人 · 深度 ≤ 6'],
    ['規則檢定', 'C', 'Fisher 雙尾 + BH（BY 敏感度）', 'q < 0.05 · 改善 ≥ 0.02'],
    ['分性別 Apriori', 'E', '單尾 Fisher + BH · productive', '挖 ≤ 3、交出 ≤ 2 條件 · ≥ 100 人 · q < 0.05 · lift ≥ 1.2 · 改善 ≥ 2 pp'],
    ['對比集', 'E', 'log 比率比 z 檢定', '44 個單一條件、4,098 個組合分別 BH'],
    ['重抽與敏感度', 'E', 'bootstrap · 參數格點 · 權重 · 年代', '100 次重抽 · 人數 50/100/150 × lift 1.15/1.2/1.3'],
    ['驗證', 'D', 'Wilson CI · 精確二項 + BH · Kish', '≥ 30 人 · 73 條一起校正'],
    ['決策樹', 'D', 'CART（scikit-learn）· 1-SE', '深度 1–8 · 5-fold CV · 每葉 ≥ 200 · 採深度 4'],
    ['K-Modes / LCA', 'E', 'Hamming 距離 / EM', 'k 2–6 · 20 起點 · 30 次重抽 ARI · LCA 1–6 類 BIC'],
    ['外部驗證', 'D', 'Mantel-Haenszel 風險比', 'Greenland-Robins 95% CI'],
    ['邏輯斯迴歸', 'D', 'statsmodels Logit', '13 個條件 · Wald CI'],
    ['分類器', 'D', 'LR · 樹 · RF · HistGB', 'LR L2 C=1 · RF 300 棵 · AUC paired bootstrap 1,000 次'],
  ];
  return (
    <Frame section="附錄" source="docs/*.md · results/*/report.md">
      <Head kicker="附錄 C · 參數總表" title="所有演算法與參數" />
      <Body top={BODY - 8}>
        <Table
          size={19}
          rowHeight={47}
          headSize={17}
          cols={[
            { label: '步驟', width: 320, render: (r: [string, string, string, string]) => <b>{r[0]}</b> },
            { label: '誰', width: 70, mono: true, render: (r) => r[1] },
            { label: '方法', width: 470, render: (r) => r[2] },
            { label: '參數', width: 820, mono: true, render: (r) => r[3] },
          ]}
          rows={rows}
        />
      </Body>
    </Frame>
  );
};

// ================================================================= speaker notes

export const notes: (string | undefined)[] = [
  `〔約 30 秒〕
大家好，我們這組的題目是「哪些條件和外遇有關」。
我們用了三份婚姻問卷，總共三萬兩千多人，用關聯規則、子群探勘、分群和分類模型來找答案。
右邊是 C 找到的規則的一小段：大括號裡是條件，右邊的數字是 lift，等一下會解釋。`,
  `〔約 50 秒〕
先講答案。
第一，婚姻「不太快樂」是最強的條件：在沒看過的驗證組，已婚男性是平均的 2.63 倍，女性 1.70 倍；同時控制其他條件，勝算比還有 3.35。
第二，男性回報外遇比較多，但 44 個條件裡有 42 個，對男女的作用一樣。
第三，婚姻可以分群，但分出來的差別其實是結婚年數。
第四，規則換一批人會縮水，中位數只剩八成的效果。
第五，這些條件不太能預測個人，AUC 只有 0.66 左右。`,
  `〔約 40 秒〕
這是整個流程，也是我們用到的技巧。
資料準備把問卷變成項目，並先切出 30% 的驗證組。
C 和 E 用 Apriori、FP-Growth、子群探勘和對比集探勘找樣式，再用 Fisher 檢定和 FDR 校正篩選。
D 負責驗證：驗證組重測、決策樹、舊問卷，最後用 K-Modes、潛在類別分析和分類模型解釋。
每頁左上角都會標出它屬於哪一步。`,
  `〔約 35 秒〕
三份資料：主資料是 GSS，1991 到 2022 年，兩萬五千多人，外遇比例 17.6%。
另外兩份是 1969 和 1974 年的雜誌問卷，它們有 GSS 沒有的結婚年數。
要注意三份的問法不一樣：一生、過去一年、花在外遇上的時間。所以我們只在同一份問卷裡比較倍數，不跨問卷比比例。`,
  `〔約 35 秒〕（可略過）
關聯規則需要「項目」。
我們把每個欄位的每個類別當成一個項目，例如「婚姻＝很快樂」。年齡這種數值先分成 5 組。
一位受訪者就變成一筆交易，像購物明細一樣。20 個條件欄總共是 69 個項目。
空白不補值，就是沒有那個項目。`,
  `〔約 40 秒〕
資料有幾個陷阱。
配偶宗教、外遇態度、婚姻快樂程度、配偶教育，空白的比例是 37% 到 60%。
右邊比較空白和有回答的人：空白的人外遇比例反而比較高，例如婚姻快樂空白的是 24.4%，有回答的是 12.8%。
原因是婚姻快樂只問目前已婚的人，所以規則裡一出現它，就等於偷偷加了「目前已婚」。E 因此只在已婚者裡找規則。
另外，「曾離婚」和「外遇態度」可能是外遇之後的結果，我們不把它們當原因。`,
  `〔約 40 秒〕
先看單一條件。實心是男性，空心是女性。
婚姻快樂程度的落差最大：很快樂的男性 13%，不太快樂的男性 44%。
每個條件下男性都比女性高，但高低的模式很像。
小孩沒有讓比例變低；曾離婚的人比例高很多，但那可能是結果而不是原因。`,
  `〔約 40 秒〕
這是驗證的關鍵設計。
我們先把 30% 的人鎖起來，叫驗證組。切法是依「年份、性別、是否外遇」分層，用雜湊排序，所以兩組外遇比例一樣，而且任何電腦都切得一樣。
右邊是 17 個年份，兩組的外遇比例最多只差 0.19 個百分點。
為什麼要這樣做？C 掃過十三萬多個組合，E 檢定了九千多條規則。從這麼多組合裡挑最強的，一定會挑到碰巧強的。只有用沒看過的人重測，才知道是不是真的。`,
  `〔約 45 秒〕
接下來是 C 的關聯規則。先用一條規則把三個指標算一次。
C01：婚姻不太快樂、而且是男性。在已婚者中有 129 人符合，其中 57 人外遇。
support 是 57 除以全部已婚者，0.5%；confidence 是 57 除以 129，44.2%；lift 是 44.2% 除以平均的 13.1%，等於 3.38。
lift 大於 1 是風險規則，小於 1 是保護規則。
右邊是這條規則的 2×2 表，C 的 Fisher 檢定用的就是這張表。因為只有 129 人，所以一定要重測：驗證組 lift 3.35，幾乎一樣。`,
  `〔約 40 秒〕
C 用 Apriori 和 FP-Growth 找頻繁項目集，參數在左邊：至少 100 人，也就是 support 0.57%，最多 6 個條件。
兩個演算法找到完全一樣的 136,167 個項目集，但 FP-Growth 快了大約 4 倍。
差別在於 Apriori 每一層都要產生候選、掃一次資料；FP-Growth 先把資料壓成一棵樹，不需要產生候選。`,
  `〔約 35 秒〕（可略過）
lift 有個問題：它偏愛很小的群體。
子群探勘用 WRAcc，就是涵蓋比例乘上比例差，把群體大小也算進去。
例如 C01 的 lift 3.38 最高，但 WRAcc 比較偏好 C26 這種一千多人的群體。
C 用 beam search 找了 400 個子群，最後 47 條裡有 8 條是子群探勘找到的，探索組有 670 到 3,733 人，8 條在驗證組的信賴區間都整段在宣稱的一側。
右圖是 47 條規則的人數和 lift：圈起來的 16 條是 WRAcc 排序選到的，人數中位數 995，其他規則只有 134。`,
  `〔約 40 秒〕
這是 C 的篩選漏斗，橫軸是對數。
從 136,167 個項目集開始，lift 門檻留下約五萬八，Fisher 檢定加 FDR 校正留下四萬四。
但其中大量重複，冗餘修剪砍掉了 97%。再要求在男女平衡版資料也出現、排除模糊標籤、多指標排序，最後人工檢查族群，留下 47 條。`,
  `〔約 40 秒〕
這是 C 的風險規則。空心點是探索組的 lift，實心點是驗證組，色帶是信賴區間。
最強的是婚姻不太快樂的已婚男性，驗證組 3.35 倍。
可以看到大部分規則在驗證組都縮了一點，但都還在 1 的右邊。下面兩條人數比較多的，幾乎沒有變。`,
  `〔約 35 秒〕
保護規則更明顯。
上面四條，探索組的 lift 只有 0.06 到 0.14，看起來非常強，但每條只有一兩百人，到了驗證組都往 1 靠，例如 C28 從 0.06 變成 0.37。
下面四條是幾千人的大群體，例如每週上教堂的女性，探索和驗證幾乎一樣。`,
  `〔約 40 秒〕
這裡我們發現一個比較基準的問題。
C 的 27 條風險規則有 19 條要求是男性，但 lift 是和男女全體比的。男性本身就是 1.28 倍，所以 lift 裡有一部分只是性別差距。
改成只和男性比，lift 變小，但 19 條裡還有 17 條至少 1.2 倍。
教訓是：lift 的大小取決於跟誰比。`,
  `〔約 40 秒〕
E 把已婚男性和已婚女性分開找規則。
男性 5,304 人、外遇 17.0%；女性 5,990 人、9.6%。
候選規則 9,716 條，FDR 校正後顯著的有 1,754 條，但真正 productive 的只有 165 條；限制在兩個條件以內、再分成三種類型，最後交接 19 條。
productive 的意思是：每多加一個條件，比例至少要再拉開 2 個百分點。`,
  `〔約 35 秒〕（可略過）
這張是 9,716 條候選規則的全貌，叫 volcano plot。橫軸是 lift，縱軸是顯著程度。
灰色是不顯著；淺色是顯著、但只是沾了單一條件的光，例如「婚姻不太快樂」再加任何一個條件。
深色才是 productive 的規則，黑圈是最後交接的 19 條。
這張圖說明：只看 p 值或 q 值會選到很多重複的規則。`,
  `〔約 40 秒〕
男女的模式一樣嗎？這是對比集探勘。
每個點是一個條件：橫軸是它在女性中的比率比，縱軸是在男性中的。落在對角線上，就表示男女作用一樣。
44 個條件中 42 個沒有顯著差別。例外是全職工作：女性較高、男性反而較低；以及「無收入或未答」，這兩個 q 都是 0.012。
4,098 個組合 BH 校正後，最小的 q 是 0.075，沒有一個小於 0.05。`,
  `〔約 40 秒〕
E 的 19 條規則到驗證組的結果。空心是探索組、實心是驗證組。
婚姻不太快樂，男性 2.60 變 2.63，女性 2.39 變 1.70，都還在。
但也有幾條幾乎消失或翻轉，例如低收入又和不同宗教的人結婚的女性，從 1.84 變成 0.83。
灰字的規則，驗證組信賴區間跨過 1，因為每條只有幾十到一百多人。`,
  `〔約 40 秒〕（可略過）
E 還提出兩個交互作用假設：婚姻「還算快樂」相對「很快樂」的落差，年輕人是不是比較大？
探索組裡男女都是：男性比率的比 2.60，p 小於百萬分之一；女性 1.51，p 等於 0.047。
到驗證組，女性是 2.30，p 等於 0.008；男性降到 1.12，p 等於 0.66。
這也再次說明：在探索組看起來很強的模式，不一定能重現。`,
  `〔約 40 秒〕
接下來是 D 的驗證。每條規則重測四次，標準全部寫成數字。
換一批人：驗證組 lift 的 95% 信賴區間，要整段在宣稱的那一側；另外做二項檢定，73 條一起用 BH 校正。
三個年代都要同一側；只看沒離過婚的人、以及加權之後，信賴區間也要在同一側。
決策樹只用來比較。`,
  `〔約 45 秒〕
結果用數字看。
73 條規則中，69 條在驗證組方向是對的，52 條信賴區間完全在宣稱的一側，校正後 q 小於 0.05 的也是 52 條。
三個年代、只看沒離過婚、加權，這三項各有 70 條在同一側。
落差最大的是 E：19 條中 17 條方向對，但只有 9 條信賴區間整段在宣稱的一側，因為驗證組每條只有幾十到一百多人。
方向錯的有 4 條，包括「有小孩」。`,
  `〔約 45 秒〕
這張是 D 最重要的分析：橫軸是探索組 lift，縱軸是驗證組 lift。落在對角線上，表示完全重現。
66 條規則中，46 條往 1 靠近，中位數只保留 80% 的效果。探索組不到 200 人的規則只保留 70%，200 人以上保留 88%。
這就是 winner's curse：從很多候選裡挑最極端的，極端的部分有一些是雜訊。所以報告時要引用驗證組的數字。`,
  `〔約 35 秒〕（可略過）
什麼樣的規則會失敗？
驗證組信賴區間沒有整段在宣稱一側的 20 條，探索組人數中位數只有 148 人；其餘 46 條是 291 人。
下面是翻轉或幾乎消失的規則，探索組都只有一兩百人。規則越小、越極端，越可能是雜訊。`,
  `〔約 40 秒〕
D 也用決策樹當作另一種方法。樹的深度 4，每片葉子至少 200 人。
它第一刀切「是否曾離婚」，接著是對外遇的態度和性別，再來才是婚姻快樂程度。宗教和小孩完全沒被用到。
比例最高的葉子是離過婚、不認為外遇總是錯的男性，大約 50%；最低是沒離過婚、婚姻很快樂、認為外遇總是錯的女性，3%。`,
  `〔約 35 秒〕（可略過）
樹的深度用 5 折交叉驗證選，1-SE 法則選 5，我們為了放得進投影片用 4，AUC 只差 0.007。驗證組 AUC 0.72。
重要性前兩名是曾離婚和外遇態度，它們都可能是結果，不是原因。
右邊是 16 片葉子在探索組和驗證組的比例，幾乎落在對角線上，最大只差 3.6 個百分點。`,
  `〔約 40 秒〕
既然離婚影響這麼大，我們只看沒離過婚的人，基準從 17.6% 降到 10%。
T09 到 T11 這三片葉子，和全體比看起來像保護因素，但和同樣沒離過婚的人比，其實偏高。它們只是「剛好沒離過婚」。
反過來，婚姻不太快樂排除離婚之後更強，從 1.54 升到 2.63，所以不是離婚造成的假象。`,
  `〔約 40 秒〕
提案的說法，我們到 1969 和 1974 年的問卷再測一次。三種顏色是三份問卷。
婚姻不太快樂在三份是 2.30、2.00、2.05 倍；婚姻很快樂、有信仰三份都低於 1；有小孩三份是 1.05、1.15、1.22，不是保護。
結婚十年以上在兩份舊問卷是 1.21 和 1.34 倍。`,
  `〔約 40 秒〕
GSS 沒有結婚年數，這兩份舊問卷有。
1974 年從婚後第一年的 4%，上升到第 9 年左右的 42%，之後就持平；1969 年也類似。
用 Mantel-Haenszel 只和婚姻滿意度相同的人比，結婚十年以上在 1974 年還是 1.48 倍；1969 年 1.28 倍，但信賴區間含 1。
但結婚年數和年齡的相關係數高達 0.89，資料分不出是婚姻久了，還是年紀大了。`,
  `〔約 40 秒〕
「有小孩就不會外遇」呢？在舊問卷，有小孩的人反而高 1.8 到 1.9 倍。
但有小孩的人通常結婚比較久。用 Mantel-Haenszel 在每個結婚年數組內比較，只剩 1.18 和 1.16 倍；改成同年齡比，還有 1.46 和 1.61 倍。
所以差距主要來自結婚年數，這也是我們在提案時的猜測。`,
  `〔約 40 秒〕
E 也把婚姻分群。因為特徵全是類別，用 K-Modes：距離是兩人有幾個欄位不同，群中心是每欄的眾數。
k 從 2 試到 6，用輪廓係數選：1974 選 4 群，1969 選 2 群。
但輪廓係數只有 0.2 左右，群和群重疊很多；1974 的 bootstrap ARI 只有 0.34，不太穩定。`,
  `〔約 35 秒〕
分出來的其實是人生階段：年齡、結婚年數和小孩。
兩份問卷都有一群是 20 到 24 歲、剛結婚、沒有小孩，外遇比例最低，大約 19%，其他群 29% 到 38%。
卡方檢定 1974 年 p 值極小，1969 年 p 等於 0.009。`,
  `〔約 40 秒〕
但這是結婚年數造成的嗎？
左圖是同一個婚齡組裡，新婚型和其他群的比例，兩條線幾乎重疊。
用 Mantel-Haenszel 在同婚齡內比，勝算比從 0.40 變成 0.94，從 0.57 變成 0.95，差別幾乎消失。
換成模型式的潛在類別分析，和 K-Modes 的 ARI 只有 0.42 和 0.31。所以一再出現的是結婚年數，不是婚姻類型。`,
  `〔約 45 秒〕
規則一次只看幾個條件。D 用邏輯斯迴歸同時控制 13 個條件，樣本是一萬四千多位已婚者。
空心是只看單一條件，實心是控制其他條件後。
婚姻不太快樂從 3.90 變成 3.35，仍是最強；60 歲以上 2.05，男性 1.73，很少上教堂 1.50，都還在。
消失的有兩個：無宗教從 1.22 變成 1.05，因為被上教堂頻率解釋；持家從 0.56 變成 0.86，因為持家者大多是女性。`,
  `〔約 40 秒〕
能用這些條件預測個人嗎？四種分類器在探索組訓練、驗證組評分。
只用背景和婚姻條件，AUC 0.63 到 0.66；加上離婚和態度，0.69 到 0.72；只用婚姻快樂是 0.58。
複雜的模型沒有比較好。
右邊的 permutation importance 顯示，預測力最高的正好是曾離婚和外遇態度，而它們可能是結果。`,
  `〔約 40 秒〕
把各種方法放在一起看。
婚姻不快樂：單一條件、規則、決策樹、迴歸和舊問卷，全部指向同一個方向；調整後勝算比 3.35。
男性 1.73、很少上教堂 1.50，方向一致但比較弱。
有小孩在每一種方法裡都不是保護因素：含 3 個以上小孩的 8 條規則全是風險規則。曾離婚和外遇態度在樹裡排第一、第二，但可能是結果。`,
  `〔約 40 秒〕
總結七個發現。
婚姻不快樂最強也最一致；男女的條件作用大多相同；重要的是上教堂頻率而不是宗教身分；有小孩的人外遇比例沒有比較低；結婚年數在前幾年上升；挑出來的規則會縮水；群體差異不等於能預測個人。`,
  `〔約 30 秒〕
限制：樣本是美國資料和自願回覆的雜誌讀者；外遇是自陳，可能少報；三份問卷問法不同；而且外遇算一生，其他條件是現在，所以只能說是關聯，不能說是原因。
另外婚姻快樂有四成空白；主要分析沒有加權，但加權後 73 條裡仍有 70 條在同一側。`,
  `〔約 30 秒〕
最後是倫理。我們不替群體貼標籤，不把結果用來判斷任何個人，只用公開、去識別化的資料，並且每個數字都附上人數和信賴區間。`,
  `〔約 15 秒〕
這是我們的分工。所有數字都可以用這幾支腳本重跑，簡報的圖表也是從結果檔直接畫出來的。謝謝大家，歡迎提問。`,
  `附錄：C 的 47 條規則完整數字（前 24 條）。問答時使用。`,
  `附錄：C 的 47 條規則完整數字（後 23 條）。問答時使用。`,
  `附錄：E 的 19 條規則，含探索組 support、confidence、lift、驗證組結果與 bootstrap 通過率。問答時使用。`,
  `附錄：所有演算法與參數。問答時使用。`,
];

export const meta: SlideMeta = {
  title: '哪些條件和外遇有關？資料探勘期末專題',
  createdAt: '2026-12-09T16:36:43.482Z',
};

export default [
  Cover,
  Answers,
  MapPage,
  DataPage,
  EncodingPage,
  MissingPage,
  EdaPage,
  SplitPage,
  MetricsPage,
  AprioriPage,
  SubgroupPage,
  FunnelPage,
  RiskRulesPage,
  ProtectiveRulesPage,
  SexInRulesPage,
  ESetupPage,
  VolcanoPage,
  ContrastPage,
  ERulesPage,
  InteractionPage,
  ChecksPage,
  NumbersPage,
  ShrinkPage,
  FailurePage,
  TreePage,
  TreeTuningPage,
  DivorcePage,
  ExternalPage,
  YearsPage,
  ChildrenPage,
  KModesPage,
  ClustersPage,
  ClusterCheckPage,
  LogitPage,
  AucPage,
  MatrixPage,
  FindingsPage,
  LimitsPage,
  EthicsPage,
  ClosingPage,
  AppendixC1,
  AppendixC2,
  AppendixE,
  AppendixParams,
] satisfies Page[];
