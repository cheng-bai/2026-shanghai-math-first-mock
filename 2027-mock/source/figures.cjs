// 几何图：除 pt17 直方图为矢量 SVG 外，其余裁自原卷 JPG，base64 内联进离线 HTML
const fs = require("fs");
const path = require("path");

const INK = "#26251f";

const DESCS = {
  hp13: "正四棱台",
  hp17: "正四棱锥",
  pt9: "骰子模型",
  pt15: "正方形折叠",
  pt17: "频率分布直方图",
  pt18: "直四棱柱",
  pd11: "空间四边形",
  pd15: "圆形轨道",
  pd17: "正方体",
};

function img(key) {
  const b64 = fs.readFileSync(path.join(__dirname, "images", `${key}.png`)).toString("base64");
  return `<img src="data:image/png;base64,${b64}" alt="${DESCS[key]}" class="fig-img">`;
}

// 普陀 17 频率分布直方图（矢量）
const pt17Svg = `<svg viewBox="0 0 270 180" class="fig" role="img" aria-label="频率分布直方图">
  <line x1="34" y1="150" x2="250" y2="150" stroke="${INK}" stroke-width="1.4"/>
  <line x1="34" y1="150" x2="34" y2="24" stroke="${INK}" stroke-width="1.4"/>
  <g fill="#ece5d5" stroke="${INK}" stroke-width="1.3">
    <rect x="34" y="135" width="43.2" height="15"/>
    <rect x="77.2" y="75" width="43.2" height="60"/>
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
</svg>`;

const FIG = Object.fromEntries(
  Object.keys(DESCS).map((k) => [k, k === "pt17" ? pt17Svg : img(k)])
);

module.exports = { FIG };
