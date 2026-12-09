import type { DesignSystem, Page, SlideMeta } from '@open-slide/core';
import { useSlidePageNumber } from '@open-slide/core';
import type { ReactNode } from 'react';

// 資料探勘期末專題：哪些條件和外遇有關？
// Every number on these pages comes from the repository's committed results
// (results/final, results/validation, results/models, docs/*.md).

export const design: DesignSystem = {
  palette: { bg: '#ffffff', text: '#191919', accent: '#5e3a8c' },
  fonts: {
    display: '"Noto Sans TC", "Noto Sans CJK TC", "PingFang TC", "Microsoft JhengHei", "Heiti TC", sans-serif',
    body: '"Noto Sans TC", "Noto Sans CJK TC", "PingFang TC", "Microsoft JhengHei", "Heiti TC", sans-serif',
  },
  typeScale: { hero: 150, body: 34 },
  radius: 18,
};

// Extra colors outside the design tokens.
const muted = '#666666';
const faint = '#9a9a9a';
const rule = '#e7e7e7';
const tint = '#f6f3fa';
const darkBg = '#1f1a27';
const darkText = '#f5f2fa';
const darkAccent = '#c9b3ec';
const darkMuted = '#a79fb5';
// Data colors, the same as the report figures.
const MEN = '#257de0';
const WOMEN = '#f47230';
const RISK = '#d33b3c';
const PROTECT = '#1757ac';
const GREY = '#9c9c9c';
const SUPPORTED = '#84b9f3';
const MIXED = '#c2c2c2';

const SIDE = 130;
const TOP = 96;

const fill = {
  width: '100%',
  height: '100%',
  position: 'relative',
  boxSizing: 'border-box',
  fontFamily: 'var(--osd-font-body)',
} as const;

// ---------------------------------------------------------------- shared frame

const Footer = ({ dark = false }: { dark?: boolean }) => {
  const { current, total } = useSlidePageNumber();
  return (
    <div
      data-role="footer"
      style={{
        position: 'absolute',
        left: SIDE,
        right: SIDE,
        bottom: 46,
        display: 'flex',
        justifyContent: 'space-between',
        fontSize: 22,
        color: dark ? darkMuted : faint,
      }}
    >
      <span>哪些條件和外遇有關？｜資料探勘期末專題</span>
      <span>
        {String(current).padStart(2, '0')} / {String(total).padStart(2, '0')}
      </span>
    </div>
  );
};

const Frame = ({ eyebrow, title, children }: { eyebrow: string; title: string; children: ReactNode }) => (
  <div style={{ ...fill, background: 'var(--osd-bg)', color: 'var(--osd-text)', padding: `${TOP}px ${SIDE}px 0` }}>
    <div style={{ fontSize: 26, fontWeight: 700, color: 'var(--osd-accent)', letterSpacing: '0.06em', lineHeight: 1.3 }}>
      {eyebrow}
    </div>
    <h2
      style={{
        margin: '10px 0 0',
        fontFamily: 'var(--osd-font-display)',
        fontSize: 64,
        fontWeight: 800,
        lineHeight: 1.2,
        whiteSpace: 'nowrap',
      }}
    >
      {title}
    </h2>
    <div style={{ marginTop: 52 }}>{children}</div>
    <Footer />
  </div>
);

const Note = ({ children }: { children: ReactNode }) => (
  <p style={{ margin: 0, fontSize: 26, lineHeight: 1.55, color: muted }}>{children}</p>
);

const Legend = ({ color, label, shape = 'dot' }: { color: string; label: string; shape?: 'dot' | 'bar' | 'ring' | 'tick' }) => (
  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 12, marginRight: 40, fontSize: 26, color: muted }}>
    {shape === 'dot' && <span style={{ width: 20, height: 20, borderRadius: 10, background: color }} />}
    {shape === 'ring' && <span style={{ width: 18, height: 18, borderRadius: 10, border: `3px solid ${color}` }} />}
    {shape === 'bar' && <span style={{ width: 28, height: 20, borderRadius: 4, background: color }} />}
    {shape === 'tick' && <span style={{ width: 5, height: 30, background: color }} />}
    {label}
  </span>
);

// ---------------------------------------------------------------- 1. cover

const Cover: Page = () => (
  <div
    style={{
      ...fill,
      background: darkBg,
      color: darkText,
      padding: `0 ${SIDE}px`,
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
    }}
  >
    <div style={{ fontSize: 30, fontWeight: 700, color: darkAccent, letterSpacing: '0.12em' }}>資料探勘期末專題</div>
    <h1
      style={{
        margin: '36px 0 0',
        fontFamily: 'var(--osd-font-display)',
        fontSize: 'var(--osd-size-hero)',
        fontWeight: 900,
        lineHeight: 1.1,
        whiteSpace: 'nowrap',
      }}
    >
      哪些條件和外遇有關？
    </h1>
    <p style={{ margin: '44px 0 0', fontSize: 44, lineHeight: 1.4, color: darkText }}>
      三份問卷、66 條規則、四種模型：換一批人再驗證一次
    </p>
    <p style={{ margin: '28px 0 0', fontSize: 28, color: darkMuted }}>
      GSS 1991–2022 · 1969 Psychology Today · 1974 Redbook
    </p>
    <Footer dark />
  </div>
);

// ---------------------------------------------------------------- 2. summary

const StatCard = ({ value, label, sub, color }: { value: string; label: string; sub: string; color: string }) => (
  <div style={{ flex: 1, background: tint, borderRadius: 'var(--osd-radius)', padding: '44px 40px' }}>
    <div style={{ fontSize: 104, fontWeight: 900, lineHeight: 1.1, color, whiteSpace: 'nowrap' }}>{value}</div>
    <div style={{ marginTop: 20, fontSize: 36, fontWeight: 700, lineHeight: 1.35 }}>{label}</div>
    <div style={{ marginTop: 14, fontSize: 28, lineHeight: 1.5, color: muted }}>{sub}</div>
  </div>
);

const Summary: Page = () => (
  <Frame eyebrow="先講結論" title="三個數字看懂這份分析">
    <div style={{ display: 'flex', gap: 40 }}>
      <StatCard value="2–2.3 倍" label="婚姻不快樂的人" sub="三份問卷的外遇比例都是平均的兩倍以上，是最強的因素" color={RISK} />
      <StatCard value="≈ 1 倍" label="有小孩的人" sub="沒有比較少外遇；舊問卷裡反而較高，因為結婚較久" color={GREY} />
      <StatCard value="45 / 66" label="換一批人仍穩健的規則" sub="規則探勘找到 66 條，換一批人後只有 3 條不成立" color={PROTECT} />
    </div>
    <p style={{ margin: '56px 0 0', fontSize: 32, lineHeight: 1.5 }}>
      所有結果都是問卷資料裡的<b>關聯</b>，不是因果，也不能用來預測任何一個人。
    </p>
  </Frame>
);

// ---------------------------------------------------------------- 3. questions

const Question = ({ n, text }: { n: number; text: string }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 32 }}>
    <div
      style={{
        width: 72,
        height: 72,
        borderRadius: 36,
        background: 'var(--osd-accent)',
        color: '#ffffff',
        fontSize: 36,
        fontWeight: 800,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        flexShrink: 0,
      }}
    >
      {n}
    </div>
    <div style={{ fontSize: 38, lineHeight: 1.4 }}>{text}</div>
  </div>
);

const Questions: Page = () => (
  <Frame eyebrow="研究問題" title="我們想回答的五個問題">
    <div style={{ display: 'flex', flexDirection: 'column', gap: 34 }}>
      <Question n={1} text="哪些個人、婚姻、宗教和家庭條件和外遇有關？" />
      <Question n={2} text="哪些條件組合的外遇比例特別高或特別低？" />
      <Question n={3} text="男性和女性的模式一樣嗎？婚姻能分成幾種類型嗎？" />
      <Question n={4} text="常見說法和找到的規則，換一批人後還成立嗎？" />
      <Question n={5} text="控制其他條件後還有關嗎？能用來預測個人嗎？" />
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 4. data

const SurveyCard = ({
  name,
  sub,
  people,
  who,
  question,
  rate,
  split,
}: {
  name: string;
  sub: string;
  people: string;
  who: string;
  question: string;
  rate: string;
  split: string;
}) => (
  <div style={{ flex: 1, border: `2px solid ${rule}`, borderRadius: 'var(--osd-radius)', padding: '36px 38px' }}>
    <div style={{ fontSize: 34, fontWeight: 800, lineHeight: 1.3 }}>{name}</div>
    <div style={{ fontSize: 26, color: muted, marginTop: 6 }}>{sub}</div>
    <div style={{ fontSize: 64, fontWeight: 900, color: 'var(--osd-accent)', marginTop: 22, lineHeight: 1.15 }}>{people}</div>
    <div style={{ fontSize: 28, lineHeight: 1.55, marginTop: 20 }}>
      <div>對象：{who}</div>
      <div>問法：{question}</div>
      <div>
        外遇比例：<b>{rate}</b>
      </div>
      <div style={{ color: muted }}>{split}</div>
    </div>
  </div>
);

const Data: Page = () => (
  <Frame eyebrow="資料" title="三份問卷，問法都不一樣">
    <div style={{ display: 'flex', gap: 36 }}>
      <SurveyCard
        name="GSS 1991–2022"
        sub="美國綜合社會調查（主要資料）"
        people="25,225 人"
        who="結過婚的美國成人"
        question="婚後是否曾外遇（一生）"
        rate="17.6%"
        split="男性 22.5%、女性 13.9%"
      />
      <SurveyCard
        name="1969 Psychology Today"
        sub="雜誌讀者自願回覆"
        people="601 人"
        who="已婚男女"
        question="過去一年是否外遇"
        rate="25.0%"
        split="男性 27.3%、女性 22.9%"
      />
      <SurveyCard
        name="1974 Redbook"
        sub="雜誌讀者自願回覆"
        people="6,366 人"
        who="已婚女性"
        question="花在外遇上的時間"
        rate="32.2%"
        split="只有女性"
      />
    </div>
    <div style={{ marginTop: 44 }}>
      <Note>
        舊問卷就是 Fair（1978）的資料，有結婚年數，可以檢查 GSS 沒有的說法。
        <br />
        三份問法不同，所以只在同一份問卷內比較，不比較哪個年代外遇比較多。
      </Note>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 5. method

const StepCard = ({ n, title, who, lines }: { n: string; title: string; who: string; lines: ReactNode }) => (
  <div style={{ flex: 1, background: tint, borderRadius: 'var(--osd-radius)', padding: '32px 28px', minHeight: 330 }}>
    <div style={{ fontSize: 30, fontWeight: 800, color: 'var(--osd-accent)' }}>{n}</div>
    <div style={{ fontSize: 34, fontWeight: 800, marginTop: 10, lineHeight: 1.3, whiteSpace: 'nowrap' }}>{title}</div>
    <div style={{ fontSize: 24, color: muted, marginTop: 6 }}>{who}</div>
    <div style={{ fontSize: 28, lineHeight: 1.55, marginTop: 18 }}>{lines}</div>
  </div>
);

const Arrow = () => (
  <div style={{ alignSelf: 'center', fontSize: 40, color: faint, flexShrink: 0 }}>→</div>
);

const Method: Page = () => (
  <Frame eyebrow="方法" title="先找規則，再換一批人檢查">
    <div style={{ display: 'flex', gap: 16 }}>
      <StepCard
        n="01"
        title="整理資料"
        who="定義與前處理"
        lines={
          <>
            三份問卷
            <br />
            統一定義
            <br />
            處理缺漏
          </>
        }
      />
      <Arrow />
      <StepCard
        n="02"
        title="切成兩半"
        who="GSS 分層隨機"
        lines={
          <>
            探索組 70%
            <br />
            驗證組 30%
          </>
        }
      />
      <Arrow />
      <StepCard
        n="03"
        title="找規則"
        who="只用探索組"
        lines={
          <>
            全體 47 條
            <br />
            男女分開 19 條
            <br />
            婚姻類型分群
          </>
        }
      />
      <Arrow />
      <StepCard
        n="04"
        title="換人檢查"
        who="每條規則都檢查"
        lines={
          <>
            驗證組重算
            <br />
            分年代、加權
            <br />
            只看沒離過婚
            <br />
            多重比較校正
          </>
        }
      />
      <Arrow />
      <StepCard
        n="05"
        title="模型"
        who="四種模型"
        lines={
          <>
            控制其他條件
            <br />
            比較預測能力
          </>
        }
      />
    </div>
    <div
      style={{
        marginTop: 44,
        display: 'flex',
        alignItems: 'center',
        gap: 28,
        fontSize: 32,
        border: `2px solid ${rule}`,
        borderRadius: 'var(--osd-radius)',
        padding: '24px 36px',
      }}
    >
      <b style={{ color: 'var(--osd-accent)', whiteSpace: 'nowrap' }}>Lift（倍數）</b>
      <span>＝ 該組的外遇比例 ÷ 同一族群的外遇比例；大於 1 較高，小於 1 較低</span>
    </div>
    <div style={{ marginTop: 28 }}>
      <Note>為什麼要換一批人？從十幾萬個組合裡挑出最強的，一定會挑到碰巧很強的組合。</Note>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 6. single conditions

const BAR_TRACK = 700;
const PctBar = ({ value, color, max }: { value: number; color: string; max: number }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 16, height: 40 }}>
    <div style={{ width: (value / max) * BAR_TRACK, height: 34, background: color, borderRadius: '0 6px 6px 0' }} />
    <span style={{ fontSize: 28, fontWeight: 700 }}>{value.toFixed(1)}%</span>
  </div>
);

const HappinessGroup = ({ label, men, women }: { label: string; men: number; women: number }) => (
  <div style={{ display: 'flex', alignItems: 'center' }}>
    <div style={{ width: 200, fontSize: 32, fontWeight: 700 }}>{label}</div>
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      <PctBar value={men} color={MEN} max={50} />
      <PctBar value={women} color={WOMEN} max={50} />
    </div>
  </div>
);

const MiniStat = ({ label, high, low }: { label: string; high: string; low: string }) => (
  <div style={{ paddingBottom: 22, borderBottom: `2px solid ${rule}` }}>
    <div style={{ fontSize: 28, fontWeight: 700 }}>{label}</div>
    <div style={{ fontSize: 28, color: muted, marginTop: 6 }}>
      <b style={{ color: RISK }}>{high}</b>　{low}
    </div>
  </div>
);

const SingleFactors: Page = () => (
  <Frame eyebrow="結果 1｜單一條件（GSS）" title="婚姻快樂程度的落差最大">
    <div style={{ display: 'flex', gap: 80 }}>
      <div style={{ flex: 1 }}>
        <div style={{ marginBottom: 30 }}>
          <Legend color={MEN} label="男性" shape="bar" />
          <Legend color={WOMEN} label="女性" shape="bar" />
          <span style={{ fontSize: 26, color: muted }}>（只問目前已婚者）</span>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 40 }}>
          <HappinessGroup label="很快樂" men={13.1} women={7.1} />
          <HappinessGroup label="還算快樂" men={21.3} women={12.2} />
          <HappinessGroup label="不太快樂" men={43.8} women={21.2} />
        </div>
      </div>
      <div style={{ width: 520, display: 'flex', flexDirection: 'column', gap: 24 }}>
        <div style={{ fontSize: 30, fontWeight: 800, color: 'var(--osd-accent)' }}>其他條件（全體）</div>
        <MiniStat label="曾離婚（可能是結果）" high="27.3%" low="從未離婚 10.0%" />
        <MiniStat label="上教堂頻率" high="幾乎不去 21.9%" low="每週去 12.9%" />
        <MiniStat label="小孩數" high="3 個以上 18.3%" low="沒有 15.8%" />
        <div style={{ fontSize: 28, lineHeight: 1.5 }}>
          每個條件下男性都比女性高，
          <br />
          但升降的模式相同。
        </div>
      </div>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 7. four claims

const Verdict = ({ label, bg, fg }: { label: string; bg: string; fg: string }) => (
  <span
    style={{
      display: 'inline-block',
      background: bg,
      color: fg,
      fontSize: 28,
      fontWeight: 800,
      padding: '8px 22px',
      borderRadius: 999,
      whiteSpace: 'nowrap',
    }}
  >
    {label}
  </span>
);

const ClaimRow = ({ saying, guess, verdict, evidence }: { saying: string; guess: string; verdict: ReactNode; evidence: ReactNode }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 36, padding: '22px 0', borderTop: `2px solid ${rule}` }}>
    <div style={{ width: 470, fontSize: 34, fontWeight: 800, lineHeight: 1.35 }}>{saying}</div>
    <div style={{ width: 380, fontSize: 26, color: muted, lineHeight: 1.45 }}>{guess}</div>
    <div style={{ width: 170 }}>{verdict}</div>
    <div style={{ flex: 1, fontSize: 28, lineHeight: 1.45 }}>{evidence}</div>
  </div>
);

const Claims: Page = () => (
  <Frame eyebrow="預期發現" title="四個常見說法，資料怎麼說？">
    <div style={{ display: 'flex', gap: 36, fontSize: 24, color: faint, paddingBottom: 12 }}>
      <div style={{ width: 470 }}>常見說法</div>
      <div style={{ width: 380 }}>提案時的猜測</div>
      <div style={{ width: 170 }}>結果</div>
      <div style={{ flex: 1 }}>依據</div>
    </div>
    <ClaimRow
      saying="「滿意度低的人容易出軌」"
      guess="應該成立，而且是最強的因素"
      verdict={<Verdict label="成立" bg={PROTECT} fg="#ffffff" />}
      evidence={
        <>
          三份問卷都是平均的 2.0–2.3 倍
          <br />
          四個說法中最強
        </>
      }
    />
    <ClaimRow
      saying="「結婚越久越容易出軌」"
      guess="不一定，可能要看婚姻滿意度"
      verdict={<Verdict label="大致成立" bg={SUPPORTED} fg="#191919" />}
      evidence={
        <>
          滿意度相同仍高 1.3–1.5 倍
          <br />
          但結婚年數和年齡分不開
        </>
      }
    />
    <ClaimRow
      saying="「有小孩就不會出軌」"
      guess="可能只是結婚年數造成的假象"
      verdict={<Verdict label="不成立" bg={RISK} fg="#ffffff" />}
      evidence={
        <>
          有小孩的人反而較高
          <br />
          同婚齡只高 1.2 倍（猜對了）
        </>
      }
    />
    <ClaimRow
      saying="「有信仰的人比較忠誠」"
      guess="應該成立"
      verdict={<Verdict label="成立" bg={PROTECT} fg="#ffffff" />}
      evidence={
        <>
          常上教堂或很虔誠的人
          <br />
          外遇比例少 17%–29%
        </>
      }
    />
  </Frame>
);

// ---------------------------------------------------------------- 8. years married

const COLUMN_H = 300;
const YearBar = ({ label, value }: { label: string; value: number }) => (
  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: 104 }}>
    <div style={{ height: COLUMN_H, display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center' }}>
      <span style={{ fontSize: 26, fontWeight: 700, marginBottom: 8 }}>{value}%</span>
      <div style={{ width: 64, height: (value / 50) * (COLUMN_H - 50), background: 'var(--osd-accent)', borderRadius: '6px 6px 0 0' }} />
    </div>
    <div style={{ fontSize: 24, color: muted, marginTop: 12, whiteSpace: 'nowrap' }}>{label}</div>
  </div>
);

const RatioPair = ({ survey, crude, adjusted }: { survey: string; crude: number; adjusted: number }) => (
  <div style={{ marginBottom: 34 }}>
    <div style={{ fontSize: 28, fontWeight: 700, marginBottom: 12 }}>{survey}</div>
    <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 8 }}>
      <div style={{ width: 170, fontSize: 24, color: muted }}>直接比</div>
      <div style={{ width: (crude - 1) * 300 + 24, height: 32, background: GREY, borderRadius: '0 6px 6px 0' }} />
      <span style={{ fontSize: 28, fontWeight: 700 }}>{crude.toFixed(2)} 倍</span>
    </div>
    <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
      <div style={{ width: 170, fontSize: 24, color: muted }}>同婚齡比</div>
      <div style={{ width: (adjusted - 1) * 300 + 24, height: 32, background: 'var(--osd-accent)', borderRadius: '0 6px 6px 0' }} />
      <span style={{ fontSize: 28, fontWeight: 700 }}>{adjusted.toFixed(2)} 倍</span>
    </div>
  </div>
);

const YearsMarried: Page = () => (
  <Frame eyebrow="預期發現｜深入看" title="結婚年數才是關鍵">
    <div style={{ display: 'flex', gap: 90 }}>
      <div>
        <div style={{ fontSize: 30, fontWeight: 800, marginBottom: 20 }}>結婚越久，外遇比例越高（1974 年）</div>
        <div style={{ display: 'flex', gap: 6, borderBottom: `2px solid ${MIXED}` }}>
          <YearBar label="未滿 1 年" value={4} />
          <YearBar label="約 2.5 年" value={22} />
          <YearBar label="約 6 年" value={34} />
          <YearBar label="約 9 年" value={42} />
          <YearBar label="約 13 年" value={41} />
          <YearBar label="約 16 年" value={45} />
          <YearBar label="約 23 年" value={43} />
        </div>
        <div style={{ marginTop: 22 }}>
          <Note>上升集中在婚後頭 9 年，之後持平；每一種婚姻滿意度都有這個上升。</Note>
        </div>
      </div>
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 30, fontWeight: 800, marginBottom: 26 }}>有小孩的人外遇比例是沒小孩的幾倍？</div>
        <RatioPair survey="1969 年問卷" crude={1.81} adjusted={1.18} />
        <RatioPair survey="1974 年問卷" crude={1.89} adjusted={1.16} />
        <Note>有小孩的人通常結婚較久；和婚齡相同的人比，差距幾乎消失。</Note>
      </div>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 9–10. combinations

const RULE_LABEL = 640;
const RULE_TRACK = 560;

const AxisTick = ({ value, max }: { value: number; max: number }) => (
  <span style={{ position: 'absolute', left: (value / max) * RULE_TRACK, transform: 'translateX(-50%)', whiteSpace: 'nowrap' }}>
    {value}%
  </span>
);

// Recessive vertical grid at each axis tick.
const Gridlines = ({ max, step }: { max: number; step: number }) => (
  <>
    {Array.from({ length: Math.round(max / step) + 1 }, (_, i) => (
      <div
        key={i}
        style={{ position: 'absolute', left: ((i * step) / max) * RULE_TRACK - 1, top: 4, bottom: 4, width: 2, background: '#f1f1f1' }}
      />
    ))}
  </>
);

const RuleRow = ({
  label,
  who,
  rate,
  low,
  high,
  base,
  max,
  color,
  result,
}: {
  label: string;
  who: string;
  rate: number;
  low: number;
  high: number;
  base: number;
  max: number;
  color: string;
  result: string;
}) => {
  const x = (v: number) => (v / max) * RULE_TRACK;
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 40, padding: '16px 0', borderTop: `2px solid ${rule}` }}>
      <div style={{ width: RULE_LABEL }}>
        <div style={{ fontSize: 30, fontWeight: 800, lineHeight: 1.35, whiteSpace: 'nowrap' }}>{label}</div>
        <div style={{ fontSize: 24, color: muted, marginTop: 4 }}>{who}</div>
      </div>
      <div style={{ position: 'relative', width: RULE_TRACK, height: 60, flexShrink: 0 }}>
        <Gridlines max={max} step={max / 4} />
        <div style={{ position: 'absolute', left: 0, right: 0, top: 29, height: 2, background: rule }} />
        <div style={{ position: 'absolute', left: x(low), width: x(high) - x(low), top: 27, height: 6, borderRadius: 3, background: color }} />
        <div style={{ position: 'absolute', left: x(base) - 3, top: 8, width: 6, height: 44, background: GREY }} />
        <div style={{ position: 'absolute', left: x(rate) - 14, top: 16, width: 28, height: 28, borderRadius: 14, background: color, border: '3px solid #ffffff' }} />
      </div>
      <div style={{ flex: 1, fontSize: 28, lineHeight: 1.4 }}>
        <b style={{ fontSize: 36 }}>{rate.toFixed(1)}%</b>
        <div style={{ color: muted }}>{result}</div>
      </div>
    </div>
  );
};

const AxisLabels = ({ max }: { max: number }) => (
  <div style={{ display: 'flex', gap: 40, fontSize: 22, color: faint, paddingBottom: 8 }}>
    <div style={{ width: RULE_LABEL }}>條件組合（只列換一批人後穩健、校正後仍顯著的）</div>
    <div style={{ position: 'relative', width: RULE_TRACK, height: 30 }}>
      <AxisTick value={0} max={max} />
      <AxisTick value={max / 4} max={max} />
      <AxisTick value={max / 2} max={max} />
      <AxisTick value={(max * 3) / 4} max={max} />
      <AxisTick value={max} max={max} />
    </div>
    <div style={{ flex: 1 }}>驗證組</div>
  </div>
);

const TopRisk: Page = () => (
  <Frame eyebrow="結果 2｜條件組合" title="換一批人後，外遇比例最高的組合">
    <div style={{ marginBottom: 20 }}>
      <Legend color={RISK} label="驗證組的外遇比例（線＝95% 信賴區間）" />
      <Legend color={GREY} label="同一族群的平均" shape="tick" />
    </div>
    <AxisLabels max={60} />
    <RuleRow label="婚姻不太快樂的男性" who="只看目前已婚者（C01）" rate={42.9} low={30.0} high={56.7} base={12.8} max={60} color={RISK} result="已婚者平均的 3.3 倍" />
    <RuleRow label="60 歲以上、3 個以上小孩、無宗教的男性" who="全體（C09）" rate={46.0} low={33.0} high={59.6} base={17.6} max={60} color={RISK} result="平均的 2.6 倍" />
    <RuleRow label="生活不太快樂的黑人男性" who="全體（C02）" rate={43.3} low={31.6} high={55.9} base={17.6} max={60} color={RISK} result="平均的 2.5 倍" />
    <RuleRow label="很少上教堂的黑人男性" who="全體（C07）" rate={39.5} low={29.6} high={50.4} base={17.6} max={60} color={RISK} result="平均的 2.2 倍" />
    <div style={{ marginTop: 18 }}>
      <Note>含「男性」的組合有一部分只是男女差距，只和男性比仍是 1.8–2.6 倍。種族反映的是群體處境，不是原因。</Note>
    </div>
  </Frame>
);

const TopProtective: Page = () => (
  <Frame eyebrow="結果 2｜條件組合" title="換一批人後，外遇比例最低的組合">
    <div style={{ marginBottom: 20 }}>
      <Legend color={PROTECT} label="驗證組的外遇比例（線＝95% 信賴區間）" />
      <Legend color={GREY} label="同一族群的平均" shape="tick" />
    </div>
    <AxisLabels max={20} />
    <RuleRow label="生活很快樂的持家女性" who="只看已婚女性（E-FS03）" rate={1.9} low={0.7} high={4.8} base={9.7} max={20} color={PROTECT} result="比平均少 81%" />
    <RuleRow label="生活很快樂的天主教持家者" who="全體（C29）" rate={1.7} low={0.3} high={8.9} base={17.6} max={20} color={PROTECT} result="比平均少 91%" />
    <RuleRow label="29 歲以下、沒有小孩的男性" who="只看已婚男性（E-MX03）" rate={3.5} low={1.2} high={9.8} base={16.3} max={20} color={PROTECT} result="比平均少 79%" />
    <RuleRow label="29 歲以下、大學、婚姻很快樂" who="只看目前已婚者（C33）" rate={2.3} low={0.6} high={8.0} base={12.8} max={20} color={PROTECT} result="比平均少 82%" />
    <div style={{ marginTop: 18 }}>
      <Note>每組只有 60–212 人，信賴區間很寬；年輕的組合可能只是時間還短。「持家」控制性別後就不顯著（見模型）。</Note>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 11. sex differences

const Finding = ({ title, children }: { title: string; children: ReactNode }) => (
  <div style={{ paddingBottom: 26, borderBottom: `2px solid ${rule}` }}>
    <div style={{ fontSize: 32, fontWeight: 800, lineHeight: 1.35 }}>{title}</div>
    <div style={{ fontSize: 28, lineHeight: 1.5, color: muted, marginTop: 8 }}>{children}</div>
  </div>
);

const SexDifferences: Page = () => (
  <Frame eyebrow="結果 3｜兩性差異" title="男性比例較高，但條件的作用大多相同">
    <div style={{ display: 'flex', gap: 90 }}>
      <div style={{ width: 560 }}>
        <div style={{ fontSize: 150, fontWeight: 900, lineHeight: 1.05, color: 'var(--osd-accent)', whiteSpace: 'nowrap' }}>42 / 44</div>
        <div style={{ fontSize: 34, fontWeight: 700, lineHeight: 1.45, marginTop: 24 }}>個單一條件，在男女之間作用相同</div>
        <div style={{ fontSize: 28, color: muted, lineHeight: 1.5, marginTop: 14 }}>
          校正多重比較後
          <br />
          4,098 個組合也沒有一個不同
        </div>
      </div>
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 30 }}>
        <Finding title="例外：全職工作">女性較高（1.19 倍），男性反而較低（0.84 倍）</Finding>
        <Finding title="年輕女性：「還算快樂」也有風險">
          40 歲以下的已婚女性，「還算快樂」比「很快樂」高 2.75 倍，
          <br />
          50 歲以上只有 1.19 倍；換一批人仍成立，男性則沒有重現。
        </Finding>
        <Finding title="兩性差距逐年縮小">男性的 lift：1990 年代 1.34 → 2000 年代 1.29 → 2010 年後 1.22</Finding>
      </div>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 12. marriage types

const TypeBar = ({ label, value, color, display }: { label: string; value: number; color: string; display?: string }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 20, marginBottom: 14 }}>
    <div style={{ width: 210, fontSize: 28 }}>{label}</div>
    <div style={{ width: (value / 45) * 560, height: 40, background: color, borderRadius: '0 6px 6px 0' }} />
    <span style={{ fontSize: 30, fontWeight: 700 }}>{display ?? `${value}%`}</span>
  </div>
);

const MarriageTypes: Page = () => (
  <Frame eyebrow="結果 4｜婚姻類型分群（K-Modes）" title="分出來的其實是人生階段">
    <div style={{ display: 'flex', gap: 100 }}>
      <div>
        <div style={{ fontSize: 30, fontWeight: 800, marginBottom: 24 }}>各類型的外遇比例</div>
        <div style={{ fontSize: 26, color: muted, marginBottom: 12 }}>1974 年問卷（4 型）</div>
        <TypeBar label="新婚型" value={19.5} color={PROTECT} />
        <TypeBar label="其他三型" value={38} color={GREY} display="各約 38%" />
        <div style={{ fontSize: 26, color: muted, margin: '26px 0 12px' }}>1969 年問卷（2 型）</div>
        <TypeBar label="新婚型" value={18.8} color={PROTECT} />
        <TypeBar label="另一型" value={28.6} color={GREY} />
      </div>
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 120, fontWeight: 900, color: 'var(--osd-accent)', lineHeight: 1.1, whiteSpace: 'nowrap' }}>0.94 / 0.95</div>
        <div style={{ fontSize: 34, fontWeight: 700, lineHeight: 1.45, marginTop: 20 }}>
          只和結婚年數相同的人比，
          <br />
          新婚型和其他人幾乎一樣
        </div>
        <div style={{ fontSize: 28, color: muted, marginTop: 10 }}>Mantel-Haenszel 勝算比；未調整時是 0.40 / 0.57</div>
        <div style={{ marginTop: 28 }}>
          <Note>
            各群主要依年齡、結婚年數和小孩分開。
            <br />
            分群結構很弱（輪廓係數約 0.2），
            <br />
            換成潛在類別分析也只有中度一致。
          </Note>
        </div>
      </div>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 13. adjusted odds ratios

const OR_LO = 0.45;
const OR_HI = 4.6;
const OR_TRACK = 760;
const orX = (v: number) => ((Math.log(v) - Math.log(OR_LO)) / (Math.log(OR_HI) - Math.log(OR_LO))) * OR_TRACK;

const OrTick = ({ value }: { value: number }) => (
  <div style={{ position: 'absolute', left: orX(value), top: 0, bottom: 0, width: 2, background: value === 1 ? MIXED : rule }} />
);

const OrRow = ({ label, odds, low, high, crude, significant }: { label: string; odds: number; low: number; high: number; crude: number; significant: boolean }) => {
  const color = significant ? RISK : GREY;
  return (
    <div style={{ display: 'flex', alignItems: 'center', height: 64 }}>
      <div style={{ width: 520, fontSize: 30, whiteSpace: 'nowrap' }}>{label}</div>
      <div style={{ position: 'relative', width: OR_TRACK, height: 64, flexShrink: 0 }}>
        <OrTick value={0.5} />
        <OrTick value={1} />
        <OrTick value={2} />
        <OrTick value={4} />
        <div style={{ position: 'absolute', left: orX(low), width: orX(high) - orX(low), top: 29, height: 6, borderRadius: 3, background: color }} />
        <div style={{ position: 'absolute', left: orX(crude) - 13, top: 19, width: 20, height: 20, borderRadius: 13, border: `3px solid ${muted}`, background: '#ffffff' }} />
        <div style={{ position: 'absolute', left: orX(odds) - 15, top: 17, width: 30, height: 30, borderRadius: 15, background: color, border: '3px solid #ffffff' }} />
      </div>
      <div style={{ width: 140, textAlign: 'right', fontSize: 32, fontWeight: 800, color: significant ? '#191919' : faint }}>
        {odds.toFixed(2)}
      </div>
    </div>
  );
};

const OrAxis = () => (
  <div style={{ display: 'flex', fontSize: 22, color: faint, marginTop: 6 }}>
    <div style={{ width: 520 }}>（括號內是對照組）</div>
    <div style={{ position: 'relative', width: OR_TRACK, height: 30 }}>
      <span style={{ position: 'absolute', left: orX(0.5) - 18 }}>0.5</span>
      <span style={{ position: 'absolute', left: orX(1) - 6 }}>1</span>
      <span style={{ position: 'absolute', left: orX(2) - 6 }}>2</span>
      <span style={{ position: 'absolute', left: orX(4) - 6 }}>4</span>
    </div>
    <div style={{ width: 140, textAlign: 'right' }}>勝算比</div>
  </div>
);

const AdjustedOdds: Page = () => (
  <Frame eyebrow="結果 5｜多變量模型（邏輯斯迴歸）" title="同時控制其他條件後，哪些還在？">
    <div style={{ marginBottom: 14 }}>
      <Legend color={RISK} label="控制後仍顯著較高" />
      <Legend color={GREY} label="控制後不顯著" />
      <Legend color={muted} label="只看這一個條件" shape="ring" />
    </div>
    <OrRow label="婚姻不太快樂（很快樂）" odds={3.35} low={2.63} high={4.26} crude={3.9} significant />
    <OrRow label="60 歲以上（29 歲以下）" odds={2.05} low={1.59} high={2.64} crude={2.04} significant />
    <OrRow label="男性（女性）" odds={1.73} low={1.54} high={1.94} crude={1.87} significant />
    <OrRow label="幾乎不去教堂（每週去）" odds={1.5} low={1.32} high={1.72} crude={1.6} significant />
    <OrRow label="3 個以上小孩（沒有）" odds={1.48} low={1.23} high={1.77} crude={1.67} significant />
    <OrRow label="黑人（白人）" odds={1.31} low={1.1} high={1.57} crude={1.4} significant />
    <OrRow label="沒有宗教（基督新教）" odds={1.05} low={0.89} high={1.23} crude={1.22} significant={false} />
    <OrRow label="持家（全職）" odds={0.86} low={0.69} high={1.09} crude={0.56} significant={false} />
    <OrAxis />
    <div style={{ marginTop: 16 }}>
      <Note>14,109 位目前已婚者，同時控制 13 個條件；離婚史與對外遇的看法可能是結果，沒有放入。</Note>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 14. prediction

const AUC_TRACK = 620;
const aucX = (v: number) => ((v - 0.5) / 0.3) * AUC_TRACK;

const AucBar = ({ value, color }: { value: number; color: string }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 14, height: 36 }}>
    <div style={{ width: aucX(value), height: 30, background: color, borderRadius: '0 6px 6px 0' }} />
    <span style={{ fontSize: 26, fontWeight: 700 }}>{value.toFixed(2)}</span>
  </div>
);

const AucModel = ({ name, background, full }: { name: string; background: number; full: number }) => (
  <div style={{ display: 'flex', alignItems: 'center' }}>
    <div style={{ width: 250, fontSize: 30, fontWeight: 700 }}>{name}</div>
    <div style={{ position: 'relative' }}>
      <AucBar value={background} color={MEN} />
      <AucBar value={full} color={WOMEN} />
    </div>
  </div>
);

const Prediction: Page = () => (
  <Frame eyebrow="結果 5｜多變量模型（探索組訓練、驗證組評分）" title="用這些條件能預測誰有外遇嗎？">
    <div style={{ display: 'flex', gap: 80 }}>
      <div>
        <div style={{ marginBottom: 22 }}>
          <Legend color={MEN} label="背景與婚姻條件" shape="bar" />
          <Legend color={WOMEN} label="再加上離婚史與看法" shape="bar" />
        </div>
        <div style={{ position: 'relative', display: 'flex', flexDirection: 'column', gap: 26 }}>
          <div style={{ position: 'absolute', left: 250 + aucX(0.576), top: -6, bottom: -6, width: 0, borderLeft: `3px dashed ${GREY}` }} />
          <AucModel name="邏輯斯迴歸" background={0.66} full={0.72} />
          <AucModel name="決策樹" background={0.64} full={0.69} />
          <AucModel name="隨機森林" background={0.66} full={0.72} />
          <AucModel name="梯度提升" background={0.63} full={0.7} />
        </div>
        <div style={{ display: 'flex', fontSize: 22, color: faint, marginTop: 14 }}>
          <div style={{ width: 250 }}>驗證組 AUC</div>
          <div>0.5 起算；虛線＝只用婚姻快樂程度（0.58）</div>
        </div>
      </div>
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 120, fontWeight: 900, lineHeight: 1.1, color: 'var(--osd-accent)', whiteSpace: 'nowrap' }}>≈ 0.7</div>
        <div style={{ fontSize: 34, fontWeight: 700, lineHeight: 1.45, marginTop: 16 }}>只能粗略排序，無法判斷個人</div>
        <div style={{ fontSize: 28, lineHeight: 1.55, color: muted, marginTop: 24 }}>
          複雜的模型沒有比較好。
          <br />
          預測力最高的是離婚史與對外遇的看法，
          <br />
          但兩者都可能是外遇之後的結果。
        </div>
      </div>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 15. validation

const STACK_TRACK = 820;
const Segment = ({ count, total, color, dark }: { count: number; total: number; color: string; dark: boolean }) => (
  <div
    style={{
      position: 'relative',
      width: (count / total) * STACK_TRACK - 3,
      height: 56,
      background: color,
      color: dark ? '#ffffff' : '#191919',
      fontSize: 26,
      fontWeight: 800,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
    }}
  >
    {(count / total) * STACK_TRACK >= 40 ? (
      count
    ) : (
      <span style={{ position: 'absolute', left: '100%', marginLeft: 12, color: '#191919' }}>{count}</span>
    )}
  </div>
);

const StackRow = ({ label, children }: { label: string; children: ReactNode }) => (
  <div style={{ display: 'flex', alignItems: 'center', marginBottom: 26 }}>
    <div style={{ width: 260, fontSize: 28, fontWeight: 700, lineHeight: 1.3 }}>{label}</div>
    <div style={{ display: 'flex', gap: 3 }}>{children}</div>
  </div>
);

const Callout = ({ value, text }: { value: string; text: string }) => (
  <div style={{ paddingBottom: 20, borderBottom: `2px solid ${rule}` }}>
    <div style={{ fontSize: 60, fontWeight: 900, color: 'var(--osd-accent)', lineHeight: 1.15 }}>{value}</div>
    <div style={{ fontSize: 26, lineHeight: 1.45, marginTop: 6 }}>{text}</div>
  </div>
);

const Validation: Page = () => (
  <Frame eyebrow="驗證" title="換一批人後，還站得住的規則有多少？">
    <div style={{ display: 'flex', gap: 60 }}>
      <div>
        <div style={{ marginBottom: 26 }}>
          <Legend color={PROTECT} label="穩健" shape="bar" />
          <Legend color={SUPPORTED} label="大致成立" shape="bar" />
          <Legend color={MIXED} label="有疑慮" shape="bar" />
          <Legend color={RISK} label="不成立" shape="bar" />
        </div>
        <StackRow label="提案假設（7）">
          <Segment count={6} total={7} color={PROTECT} dark />
          <Segment count={1} total={7} color={RISK} dark />
        </StackRow>
        <StackRow label="C 整體規則（47）">
          <Segment count={36} total={47} color={PROTECT} dark />
          <Segment count={10} total={47} color={SUPPORTED} dark={false} />
          <Segment count={1} total={47} color={RISK} dark />
        </StackRow>
        <StackRow label="E 男女分開（19）">
          <Segment count={9} total={19} color={PROTECT} dark />
          <Segment count={8} total={19} color={SUPPORTED} dark={false} />
          <Segment count={2} total={19} color={RISK} dark />
        </StackRow>
        <StackRow label="決策樹葉節點（16）">
          <Segment count={12} total={16} color={PROTECT} dark />
          <Segment count={1} total={16} color={SUPPORTED} dark={false} />
          <Segment count={3} total={16} color={MIXED} dark={false} />
        </StackRow>
        <Note>穩健＝驗證組、三個年代、沒離過婚、加權都通過。</Note>
      </div>
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 22 }}>
        <Callout value="50 / 51" text="穩健規則在校正多重比較後仍顯著" />
        <Callout value="46 / 66" text="規則的倍數在新樣本變小，應引用驗證組數字" />
        <Callout value="2 / 12" text="重抽樣評為 A 級的規則，換一批人卻不成立" />
      </div>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 16. consensus

const ConsensusRow = ({ condition, verdict, evidence, color }: { condition: string; verdict: string; evidence: string; color: string }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 36, padding: '26px 0', borderTop: `2px solid ${rule}` }}>
    <div style={{ width: 360, fontSize: 32, fontWeight: 800 }}>{condition}</div>
    <div style={{ width: 330, fontSize: 30, fontWeight: 800, color }}>{verdict}</div>
    <div style={{ flex: 1, fontSize: 28, lineHeight: 1.45, color: muted }}>{evidence}</div>
  </div>
);

const Consensus: Page = () => (
  <Frame eyebrow="綜合" title="各種方法都同意的結論">
    <ConsensusRow condition="婚姻不快樂" verdict="最強、最一致" evidence="三份問卷都是 2 倍以上；控制其他條件後勝算比仍是 3.35" color={RISK} />
    <ConsensusRow condition="很少上教堂" verdict="一致，但較弱" evidence="控制後勝算比 1.50；有沒有宗教本身不重要；差距逐年縮小" color={RISK} />
    <ConsensusRow condition="有小孩" verdict="不是保護因素" evidence="有小孩反而較高，主要因為結婚較久" color={muted} />
    <ConsensusRow condition="男性" verdict="較高" evidence="控制後勝算比 1.73；男女差距逐年縮小" color={RISK} />
    <ConsensusRow condition="年輕、新婚" verdict="較低" evidence="外遇算一生，可能只是經過的時間還短" color={PROTECT} />
    <ConsensusRow condition="曾離婚、對外遇的看法" verdict="很強，但可能是結果" evidence="預測力最高，但不能當成外遇的原因" color={muted} />
  </Frame>
);

// ---------------------------------------------------------------- 17. limits and ethics

const ListCard = ({ title, children }: { title: string; children: ReactNode }) => (
  <div style={{ flex: 1, background: tint, borderRadius: 'var(--osd-radius)', padding: '40px 44px' }}>
    <div style={{ fontSize: 38, fontWeight: 800, color: 'var(--osd-accent)' }}>{title}</div>
    <div style={{ marginTop: 26, display: 'flex', flexDirection: 'column', gap: 18 }}>{children}</div>
  </div>
);

const Item = ({ children }: { children: ReactNode }) => (
  <div style={{ display: 'flex', alignItems: 'baseline', gap: 18, fontSize: 30, lineHeight: 1.45 }}>
    <span style={{ width: 10, height: 10, borderRadius: 5, background: 'var(--osd-accent)', flexShrink: 0, transform: 'translateY(-6px)' }} />
    <span>{children}</span>
  </div>
);

const LimitsEthics: Page = () => (
  <Frame eyebrow="限制與倫理" title="怎麼看、怎麼用這些結果">
    <div style={{ display: 'flex', gap: 40 }}>
      <ListCard title="限制">
        <Item>美國資料；舊問卷是自願回覆的雜誌讀者</Item>
        <Item>自己回報的敏感問題，可能少報</Item>
        <Item>三份問卷問法不同，只比方向和倍數</Item>
        <Item>外遇算一生、條件是現在：先後不明</Item>
        <Item>關聯不是因果</Item>
      </ListCard>
      <ListCard title="倫理">
        <Item>不替性別、種族、宗教貼標籤</Item>
        <Item>不用來判斷伴侶、員工或任何個人</Item>
        <Item>只用公開、去識別化的調查資料</Item>
        <Item>照實報告不確定性和不成立的結果</Item>
      </ListCard>
    </div>
  </Frame>
);

// ---------------------------------------------------------------- 18. closing

const ClosingPoint = ({ n, text }: { n: string; text: string }) => (
  <div style={{ display: 'flex', gap: 28, alignItems: 'baseline', fontSize: 42, lineHeight: 1.4 }}>
    <span style={{ color: darkAccent, fontWeight: 900 }}>{n}</span>
    <span>{text}</span>
  </div>
);

const Closing: Page = () => (
  <div
    style={{
      ...fill,
      background: darkBg,
      color: darkText,
      padding: `0 ${SIDE}px`,
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
    }}
  >
    <div style={{ fontSize: 30, fontWeight: 700, color: darkAccent, letterSpacing: '0.12em' }}>結論</div>
    <div style={{ display: 'flex', flexDirection: 'column', gap: 30, marginTop: 44 }}>
      <ClosingPoint n="1" text="婚姻快樂程度是最強、最一致的因素" />
      <ClosingPoint n="2" text="「有小孩就不會出軌」不成立；結婚年數才是關鍵" />
      <ClosingPoint n="3" text="規則要換一批人驗證；條件只能描述群體，不能預測個人" />
    </div>
    <div style={{ marginTop: 90, fontSize: 64, fontWeight: 900 }}>謝謝聆聽・Q&amp;A</div>
    <Footer dark />
  </div>
);

// ---------------------------------------------------------------- exports

export const meta: SlideMeta = {
  title: '哪些條件和外遇有關？資料探勘期末專題',
  createdAt: '2026-12-09T16:36:43.482Z',
};

export default [
  Cover,
  Summary,
  Questions,
  Data,
  Method,
  SingleFactors,
  Claims,
  YearsMarried,
  TopRisk,
  TopProtective,
  SexDifferences,
  MarriageTypes,
  AdjustedOdds,
  Prediction,
  Validation,
  Consensus,
  LimitsEthics,
  Closing,
] satisfies Page[];


export const notes: (string | undefined)[] = [
  `〔約 30 秒〕
大家好，我們這組的題目是「哪些條件和外遇有關」。
我們用三份問卷做資料探勘，找出和外遇有關的條件與條件組合，再換一批人檢查這些規則是不是真的。
接下來大約 15 分鐘，我會先講結論，再說明資料、方法、結果和驗證。`,
  `〔約 55 秒〕
先講三個數字。
第一，婚姻不快樂的人，外遇比例在三份問卷裡都是平均的兩倍以上，是最強的因素。
第二，大家常說「有小孩就不會出軌」，但資料裡有小孩的人並沒有比較少，舊問卷甚至比較高。
第三，我們找到的 66 條規則，換一批人檢查後有 45 條仍然穩健，只有 3 條不成立。
先強調：這些都是關聯，不是因果，也不能拿來預測某一個人。`,
  `〔約 40 秒〕
我們想回答五個問題：
哪些條件和外遇有關；哪些組合特別高或特別低；男女是否不同、婚姻能不能分類型；
找到的規則和常見說法換一批人還成立嗎；最後，控制其他條件後還有沒有關、能不能預測個人。
最後一個是期末補充的模型分析。`,
  `〔約 55 秒〕
資料有三份。
主要是美國綜合社會調查 GSS，1991 到 2022 年，兩萬五千多位結過婚的成人，問的是婚後有沒有和配偶以外的人發生性關係，算的是一生。
另外兩份是 1969 和 1974 年的雜誌問卷，也就是 Fair 1978 年論文用的資料，分別問過去一年和花在外遇上的時間。
三份問法不同，所以我們只在同一份問卷裡比較，不會說哪個年代外遇比較多。舊問卷有結婚年數，可以檢查 GSS 沒辦法檢查的說法。`,
  `〔約 65 秒〕
分析流程有五步。
A 先整理三份資料的定義和缺漏。接著把 GSS 依年份、性別、是否外遇分層，切成 70% 的探索組和 30% 的驗證組。
C 和 E 只用探索組找規則：C 看全體，留下 47 條；E 把已婚男性和女性分開，留下 19 條，也做了婚姻類型分群。
D 再用驗證組、三個年代、只看沒離過婚的人、加權四種方式檢查每條規則，最後用模型控制其他條件。
下面的 lift 就是倍數：某一組的外遇比例除以全體的比例，大於 1 代表比較高。
為什麼要換一批人？因為從十幾萬個組合裡挑最強的，一定會挑到碰巧很強的組合。`,
  `〔約 55 秒〕
先看單一條件。婚姻快樂程度的落差最大：
婚姻很快樂的男性大約 13%，不太快樂的男性將近 44%；女性從 7% 升到 21%。
每一個條件下男性都比女性高，但升降的模式大致相同。
右邊是其他條件：曾經離婚的人 27%，不過離婚也可能是外遇的結果；幾乎不去教堂的人 22%，每週去的 13%；小孩數的差別不大。`,
  `〔約 75 秒〕
這一頁是我們的預期發現。提案時我們對四個常見說法先做了猜測。
第一，「滿意度低的人容易出軌」：成立，而且最強，三份問卷都是平均的兩倍以上。
第二，「結婚越久越容易出軌」：大致成立，只比滿意度相同的人仍然高 1.3 到 1.5 倍，但結婚年數和年齡分不開。
第三，「有小孩就不會出軌」：不成立，有小孩的人反而比較高；只比結婚年數相同的人，差距只剩 1.2 倍。我們猜它是結婚年數造成的假象，猜對了。
第四，「有信仰的人比較忠誠」：成立，常上教堂或很虔誠的人少了 17% 到 29%。`,
  `〔約 50 秒〕
再深入看結婚年數。
左邊是 1974 年的問卷：婚後第一年只有 4% 有外遇，到第 9 年左右升到 42%，之後就持平，所以上升集中在婚後頭幾年。
右邊解釋為什麼有小孩的人反而比較高：有小孩的人通常結婚比較久。直接比，有小孩的人是沒小孩的 1.8 到 1.9 倍；只和結婚年數相同的人比，只剩 1.2 倍左右。
（時間不夠時，這頁可以跳過。）`,
  `〔約 60 秒〕
接下來是條件組合。這裡只列換一批人後仍然穩健、而且校正多重比較後仍顯著的組合。
比例最高的是婚姻不太快樂的已婚男性，驗證組 43%，是已婚者平均的 3.3 倍；60 歲以上、有 3 個以上小孩、沒有宗教的男性是 46%。
要注意，這些組合多數包含「男性」，有一部分只是男女差距；只和男性比，仍然是 1.8 到 2.6 倍。
種族的條件可能反映收入、地區這類群體處境，不代表是種族本身造成的。`,
  `〔約 50 秒〕
比例最低的組合只有 2% 到 4%：生活很快樂的已婚持家女性、生活很快樂的天主教持家者，以及 29 歲以下、沒有小孩或婚姻很快樂的已婚者。
反覆出現的是「很快樂」和「年輕」。
不過這些組合只有幾十到兩百人，信賴區間很寬；年輕的組合比例低，也可能只是時間還短。
另外，「持家」在控制性別後就不顯著了，等一下的模型會再提到。`,
  `〔約 55 秒〕
男女有什麼不同？男性回報外遇的比例比較高，但 E 比較了 44 個單一條件，校正後有 42 個在男女之間作用相同，四千多個組合也沒有一個不同。
例外是全職工作：女性較高、男性反而較低。
另一個發現是：40 歲以下的已婚女性，「還算快樂」和「很快樂」的落差特別大，換一批人後仍然成立，但男性沒有重現。
最後，男女差距逐年縮小。`,
  `〔約 45 秒〕
E 也試著把 1969 和 1974 年的已婚者分成幾種婚姻類型。
結果分出來的其實是人生階段，主要依年齡、結婚年數和小孩分開。
新婚型的外遇比例最低，大約 19%，其他類型 29% 到 38%。但只和結婚年數相同的人比，新婚型和其他人幾乎一樣，勝算比 0.94 和 0.95。
所以「婚姻類型」只是方便的描述，真正穩定的是結婚年數。
（時間不夠時，這頁可以跳過。）`,
  `〔約 65 秒〕
前面都是一次看一個條件或一個組合。這一頁用邏輯斯迴歸同時控制 13 個條件，看哪些關聯還在。
紅點是控制後仍顯著較高，灰點是不再顯著，空心圈是只看這一個條件的結果。
婚姻不太快樂仍然最強，勝算比 3.35；男性 1.73；幾乎不去教堂 1.5；有 3 個以上小孩 1.48，控制年齡後仍然比較高。
反過來，「沒有宗教」和「持家」控制後就不顯著了：真正有關的是上教堂的頻率，而持家的人大多是女性。`,
  `〔約 55 秒〕
那能不能用這些條件預測誰有外遇？我們用四種模型，只用探索組訓練，在驗證組評分。
只用背景和婚姻條件，AUC 大約 0.63 到 0.66；再加上離婚史和對外遇的看法，升到 0.69 到 0.72。
複雜的模型沒有比較好，邏輯斯迴歸和隨機森林最好。
預測力主要來自離婚史和對外遇的看法，這兩個剛好都可能是外遇之後的結果。AUC 0.7 代表只能粗略排序，不能判斷任何一個人。`,
  `〔約 60 秒〕
最後是驗證總覽。
提案的 7 個說法有 6 個穩健；C 的 47 條有 36 條穩健、10 條大致成立、1 條不成立；E 的 19 條有 9 條穩健、8 條大致成立、2 條不成立。
校正多重比較後，51 條穩健規則中有 50 條仍然顯著。
我們也學到兩件事：第一，規則換一批人後倍數普遍變小，66 條裡有 46 條變小，所以要引用驗證組的數字；
第二，在同一批人裡重抽樣很穩定，不代表換一批人也成立，12 條 A 級規則中就有 2 條不成立。`,
  `〔約 50 秒〕
把所有方法放在一起，有幾個結論是一致的。
婚姻不快樂是最強、最一致的因素。很少上教堂的人比較高，但差距較小、而且逐年縮小，有沒有宗教本身不重要。
有小孩不是保護因素，主要是結婚比較久。男性比較高，但差距縮小。年輕或新婚比較低，可能只是時間短。
離婚史和對外遇的看法預測力很強，但可能是外遇的結果，不能當成原因。`,
  `〔約 50 秒〕
這份分析有幾個限制：資料是美國的，舊問卷是自願回覆的雜誌讀者；外遇是自己回報的敏感問題，可能少報；
三份問卷問法不同；外遇算的是一生，但快樂程度是現在的狀況，所以先後順序不清楚。
倫理上，我們不替任何性別、種族或宗教貼標籤，結果也不能拿來判斷伴侶或任何個人。
我們只用公開、去識別化的資料，也把不成立的結果照實報告。`,
  `〔約 30 秒〕
總結三點：
第一，婚姻快樂程度是最強、最一致的因素；
第二，「有小孩就不會出軌」不成立，結婚年數才是關鍵；
第三，資料探勘找到的規則一定要換一批人驗證，而且這些條件只能描述群體，不能預測個人。
謝謝大家，歡迎提問。`,
];
