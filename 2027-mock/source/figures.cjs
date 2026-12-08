// 几何示意图：SVG 与 tex/ 目录下 TikZ 源码一一对应
const INK = "#26251f";
const HID = "#7a7466";
const FILL = "#fbf8f1";

function esc(s) { return s; }

function line(x1, y1, x2, y2, hid = false, w = 1.5) {
  return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${hid ? HID : INK}" stroke-width="${w}" stroke-dasharray="${hid ? "4 3" : "none"}" stroke-linecap="round" stroke-linejoin="round"/>`;
}

function poly(pts, hid = false, w = 1.5, fill = FILL) {
  const p = pts.map(([x, y]) => `${x},${y}`).join(" ");
  return `<polygon points="${p}" fill="${fill}" stroke="${hid ? HID : INK}" stroke-width="${w}" stroke-dasharray="${hid ? "4 3" : "none"}" stroke-linejoin="round"/>`;
}

function dot(x, y, r = 2.4) {
  return `<circle cx="${x}" cy="${y}" r="${r}" fill="${INK}"/>`;
}

function label(x, y, t, anchor = "middle", size = 13) {
  return `<text x="${x}" y="${y}" font-size="${size}" fill="${INK}" font-family="'Songti SC','Noto Serif SC',serif" text-anchor="${anchor}">${t}</text>`;
}

const FIG = {
  // 黄浦 13 正四棱台
  hp13: `<svg viewBox="0 0 220 180" class="fig" role="img" aria-label="正四棱台">
  ${poly([[38,150],[148,150],[186,114],[76,114]], true)}
  ${poly([[58,84],[132,84],[158,58],[84,58]])}
  ${line(38,150,58,84)}${line(148,150,132,84)}${line(186,114,158,58)}${line(76,114,84,58,true)}
  ${label(30,166,"A","start")}${label(150,166,"B")}${label(194,118,"C","start")}${label(64,112,"D","end")}
  ${label(46,80,"A₁","end")}${label(136,80,"B₁")}${label(166,54,"C₁","start")}${label(74,54,"D₁","end")}
</svg>`,

  // 黄浦 17 正四棱锥
  hp17: `<svg viewBox="0 0 220 180" class="fig" role="img" aria-label="正四棱锥">
  ${poly([[38,150],[148,150],[186,114],[76,114]], true)}
  ${line(112,26,38,150)}${line(112,26,148,150)}${line(112,26,186,114)}${line(112,26,76,114)}
  ${line(38,150,186,114,true)}${line(148,150,76,114,true)}${line(112,26,112,132,true)}
  ${dot(112,132)}
  ${label(112,16,"P")}${label(30,166,"A","start")}${label(150,166,"B")}${label(194,118,"C","start")}${label(64,112,"D","end")}${label(120,140,"O")}
</svg>`,

  // 普陀 9 骰子（截角正方体 + 半球点数）
  pt9: `<svg viewBox="0 0 180 170" class="fig" role="img" aria-label="骰子模型">
  ${poly([[38,128],[116,128],[116,62],[38,62]])}
  ${poly([[38,62],[116,62],[146,40],[68,40]])}
  ${poly([[116,128],[116,62],[146,40],[146,106]])}
  ${line(68,106,38,128,true)}${line(68,106,146,106,true)}${line(68,106,68,40,true)}
  ${dot(77,95)}
  ${dot(62,52)}${dot(122,48)}
  ${dot(124,70)}${dot(140,60)}${dot(124,100)}${dot(140,90)}${dot(132,80)}
</svg>`,

  // 普陀 15 正方形折叠（ABFE 为正面，D 在 AE 延长线上；C 为折前位置，P 为折后位置）
  pt15: `<svg viewBox="0 0 220 170" class="fig" role="img" aria-label="正方形折叠">
  ${line(34,148,34,58)}
  ${line(34,148,166,148)}
  ${line(166,148,166,104)}
  ${line(34,104,166,104)}
  ${line(34,58,166,104,true)}
  ${line(34,58,198,58,true)}
  ${line(166,104,198,58,true)}
  ${line(34,58,138,24)}
  ${line(34,104,138,24)}
  ${line(138,24,166,104)}
  ${label(24,158,"A","start")}${label(168,158,"B")}${label(174,108,"F","start")}${label(22,102,"E","end")}${label(26,54,"D","end")}${label(204,56,"C","start")}${label(138,16,"P")}
</svg>`,

  // 普陀 17 频率分布直方图
  pt17: `<svg viewBox="0 0 270 180" class="fig" role="img" aria-label="频率分布直方图">
  <line x1="34" y1="150" x2="250" y2="150" stroke="${INK}" stroke-width="1.4"/>
  <line x1="34" y1="150" x2="34" y2="24" stroke="${INK}" stroke-width="1.4"/>
  <g fill="#ece5d5" stroke="${INK}" stroke-width="1.3">
    <rect x="34" y="135" width="43.2" height="15"/>
    <rect x="77.2" y="105" width="43.2" height="45"/>
    <rect x="120.4" y="30" width="43.2" height="120"/>
    <rect x="163.6" y="90" width="43.2" height="60"/>
    <rect x="206.8" y="120" width="43.2" height="30"/>
  </g>
  <g font-size="10.5" fill="${INK}" font-family="'Songti SC',serif" text-anchor="end">
    <text x="30" y="139">0.02</text><text x="30" y="124">0.04</text><text x="30" y="109" font-style="italic">a</text><text x="30" y="94">0.08</text><text x="30" y="34">0.16</text>
  </g>
  <g font-size="10.5" fill="${INK}" font-family="'Songti SC',serif" text-anchor="middle">
    <text x="34" y="164">7.5</text><text x="77.2" y="164">10</text><text x="120.4" y="164">12.5</text><text x="163.6" y="164">15</text><text x="206.8" y="164">17.5</text><text x="250" y="164">20</text>
  </g>
  <text x="18" y="30" font-size="10.5" fill="${INK}" font-family="'Songti SC',serif" text-anchor="middle">频率</text>
  <text x="18" y="43" font-size="10.5" fill="${INK}" font-family="'Songti SC',serif" text-anchor="middle">组距</text>
  <text x="238" y="164" font-size="10" fill="${INK}" font-family="'Songti SC',serif" text-anchor="end">自习时间/小时</text>
</svg>`,

  // 普陀 18 直四棱柱（梯形内接于圆）
  pt18: `<svg viewBox="0 0 220 180" class="fig" role="img" aria-label="直四棱柱">
  <ellipse cx="110" cy="130" rx="72" ry="22" fill="none" stroke="${INK}" stroke-width="1.3"/>
  ${poly([[70,147],[124,147],[176,128],[44,128]], true)}
  ${line(70,147,70,69)}${line(124,147,124,69)}${line(176,128,176,50)}${line(44,128,44,50)}
  ${poly([[70,69],[124,69],[176,50],[44,50]])}
  ${dot(110,128,2)}
  ${label(116,124,"O")}
  ${label(62,162,"A","end")}${label(126,162,"B")}${label(184,132,"C","start")}${label(32,132,"D","end")}
  ${label(56,66,"A₁","end")}${label(128,66,"B₁")}${label(184,54,"C₁","start")}${label(32,54,"D₁","end")}
</svg>`,

  // 浦东 11 空间四边形
  pd11: `<svg viewBox="0 0 220 170" class="fig" role="img" aria-label="空间四边形">
  ${line(38,140,182,140)}${line(38,140,110,36)}${line(182,140,110,36)}
  ${line(38,140,98,104)}${line(182,140,98,104)}${line(98,104,110,36,true)}
  ${dot(98,104)}
  ${label(26,146,"A","end")}${label(190,146,"B","start")}${label(110,26,"C")}${label(106,114,"D")}
</svg>`,

  // 浦东 15 圆形轨道
  pd15: `<svg viewBox="0 0 190 170" class="fig" role="img" aria-label="圆形轨道">
  <circle cx="95" cy="90" r="56" fill="none" stroke="${INK}" stroke-width="1.4"/>
  ${line(95,90,136,52)}${line(95,90,46,62)}${line(136,52,46,62)}
  ${dot(95,90,2.2)}${dot(151,90,2.4)}${dot(136,52,2.4)}${dot(46,62,2.4)}
  ${label(88,106,"O")}${label(158,94,"P","start")}${label(143,48,"A","start")}${label(36,58,"B","end")}
</svg>`,

  // 浦东 17 正方体
  pd17: `<svg viewBox="0 0 200 180" class="fig" role="img" aria-label="正方体">
  ${poly([[36,150],[134,150],[168,116],[70,116]], true)}
  ${poly([[36,72],[134,72],[168,38],[70,38]])}
  ${line(36,150,36,72)}${line(134,150,134,72)}${line(168,116,168,38)}${line(70,116,70,38,true)}
  ${line(53,133,168,77)}${line(36,111,134,72)}${line(36,111,70,38)}
  ${dot(53,133)}${dot(168,77)}${dot(36,111)}
  ${label(26,164,"A","end")}${label(136,164,"B")}${label(176,120,"C","start")}${label(60,114,"D","end")}
  ${label(24,70,"A₁","end")}${label(136,70,"B₁")}${label(176,34,"C₁","start")}${label(60,34,"D₁","end")}
  ${label(42,142,"E","end")}${label(176,82,"F","start")}${label(24,116,"G","end")}
</svg>`,
};

module.exports = { FIG };
