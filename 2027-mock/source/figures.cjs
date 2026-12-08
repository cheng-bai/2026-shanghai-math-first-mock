// 几何图：裁自原卷 JPG，base64 内联进离线 HTML；images/ 保留原始裁剪稿
const fs = require("fs");
const path = require("path");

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

const FIG = Object.fromEntries(Object.keys(DESCS).map((k) => [k, img(k)]));

module.exports = { FIG };
