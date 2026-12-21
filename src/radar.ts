/**
 * 六维能力雷达图：纯函数生成内联 SVG，不依赖外部库。
 * 六边形顶点从正上方开始顺时针排列；数据半径按答对率映射。
 * 颜色全部走项目 CSS 变量，字号走 --fs-base，跟随字号/高对比度设置。
 */
import type { AbilityStat } from './core/ability';

const CX = 132;
const CY = 116;
const R = 72;
const LEVELS = [0.25, 0.5, 0.75, 1];

/** 第 i 个顶点的坐标（i=0 为正上方，顺时针）。 */
function point(index: number, total: number, radius: number): [number, number] {
  const angle = -Math.PI / 2 + (index / total) * Math.PI * 2;
  return [CX + Math.cos(angle) * radius, CY + Math.sin(angle) * radius];
}

function polygonPoints(total: number, radius: number): string {
  return Array.from({ length: total }, (_, i) => point(i, total, radius).map((n) => n.toFixed(1)).join(',')).join(' ');
}

/** 标签锚点：按顶点相对中心的水平位置决定对齐方式。 */
function labelAnchor(x: number): 'start' | 'middle' | 'end' {
  if (x > CX + 12) return 'start';
  if (x < CX - 12) return 'end';
  return 'middle';
}

/**
 * 生成雷达图 SVG。数据不足时返回空态提示（由调用方判断，本函数始终画图）。
 */
export function radarSvg(stats: AbilityStat[]): string {
  const total = stats.length || 6;
  const grid = LEVELS.map((level) =>
    `<polygon class="radar-grid" points="${polygonPoints(total, R * level)}" />`
  ).join('');
  const axes = stats.map((_, i) => {
    const [x, y] = point(i, total, R);
    return `<line class="radar-axis" x1="${CX}" y1="${CY}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" />`;
  }).join('');
  const labels = stats.map((dim, i) => {
    const [x, y] = point(i, total, R + 20);
    const anchor = labelAnchor(x);
    const dy = y < CY - R ? 0 : y > CY + R ? 5 : 4;
    return `<text class="radar-label" x="${x.toFixed(1)}" y="${(y + dy).toFixed(1)}" text-anchor="${anchor}">${dim.name}</text>`;
  }).join('');
  const dataPoints = stats.map((dim, i) => {
    const ratio = Math.max(0, Math.min(1, dim.accuracy / 100));
    const [x, y] = point(i, total, R * ratio);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(' ');
  const dots = stats.map((dim, i) => {
    const ratio = Math.max(0, Math.min(1, dim.accuracy / 100));
    const [x, y] = point(i, total, R * ratio);
    return `<circle class="radar-dot" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3"><title>${dim.name}：${dim.accuracy}%（作答 ${dim.answered} 题）</title></circle>`;
  }).join('');

  return `<svg class="radar-svg" viewBox="0 0 264 232" role="img" aria-label="题型能力雷达图">
    ${grid}
    ${axes}
    <polygon class="radar-area" points="${dataPoints}" />
    ${dots}
    ${labels}
  </svg>`;
}
