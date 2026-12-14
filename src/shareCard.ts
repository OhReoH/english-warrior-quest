/**
 * 学习报告分享卡片：用 Canvas 纯前端绘制，不引入任何图片库或外部素材。
 * 输出 750x1200 的 PNG dataURL，可直接 <a download> 保存或分享。
 * 配色沿用全站儿童蜡笔风（奶油底 / 手绘墨线 / 薄荷与芥末）。
 */
import type { ReportSummary, TrendDay } from './core/report';

const W = 750;
const H = 1200;
const INK = '#4f4c2e';
const MUTED = '#8a8672';
const OCHRE = '#d79a55';
const MUSTARD = '#f2cf83';
const MINT = '#8ad4bc';
const CREAM = '#fdf8e9';
const PRIMARY = '#3d6ea8';

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number): void {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

/** 儿童蜡笔风虚线框：用短线段手绘，不追求笔直 */
function handFrame(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number): void {
  ctx.save();
  ctx.strokeStyle = OCHRE;
  ctx.lineWidth = 3;
  ctx.setLineDash([14, 8]);
  roundRect(ctx, x, y, w, h, 26);
  ctx.stroke();
  ctx.restore();
}

/** 返回 PNG dataURL。所有数据来自 reportSummary / trendDays 的派生结果。 */
export function drawReportCard(summary: ReportSummary, trend: TrendDay[], now = new Date()): string {
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('Canvas 2D 不可用');

  // 背景：奶油底 + 顶部薄荷波浪
  ctx.fillStyle = CREAM;
  ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = 'rgba(138, 212, 188, 0.35)';
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(W, 0);
  ctx.lineTo(W, 180);
  ctx.quadraticCurveTo(W / 2, 260, 0, 150);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = 'rgba(242, 207, 131, 0.35)';
  ctx.beginPath();
  ctx.arc(660, 90, 70, 0, Math.PI * 2);
  ctx.fill();

  const date = `${now.getFullYear()}.${String(now.getMonth() + 1).padStart(2, '0')}.${String(now.getDate()).padStart(2, '0')}`;
  ctx.textAlign = 'center';
  ctx.fillStyle = PRIMARY;
  ctx.font = 'bold 54px sans-serif';
  ctx.fillText('英语勇士', W / 2, 96);
  ctx.fillStyle = INK;
  ctx.font = 'bold 34px sans-serif';
  ctx.fillText('学习报告', W / 2, 148);
  ctx.fillStyle = MUTED;
  ctx.font = '24px sans-serif';
  ctx.fillText(date, W / 2, 192);

  // 概览数字（2x2）
  const tiles: Array<[string, string]> = [
    ['累计作答', String(summary.totalAnswered)],
    ['答对率', `${summary.accuracy}%`],
    ['连续打卡', `${summary.streak} 天`],
    ['学习天数', `${summary.daysLearned} 天`]
  ];
  const tileW = 300;
  const tileH = 140;
  const gapX = 24;
  const gapY = 20;
  const startX = (W - tileW * 2 - gapX) / 2;
  const startY = 240;
  tiles.forEach(([label, value], i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    const x = startX + col * (tileW + gapX);
    const y = startY + row * (tileH + gapY);
    ctx.fillStyle = i % 2 === 0 ? '#eef5ff' : '#fff8e8';
    roundRect(ctx, x, y, tileW, tileH, 20);
    ctx.fill();
    ctx.strokeStyle = i % 2 === 0 ? MINT : MUSTARD;
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.fillStyle = PRIMARY;
    ctx.font = 'bold 50px sans-serif';
    ctx.fillText(value, x + tileW / 2, y + 70);
    ctx.fillStyle = INK;
    ctx.font = '26px sans-serif';
    ctx.fillText(label, x + tileW / 2, y + 112);
  });

  // 14 天趋势
  const chartY = 570;
  ctx.textAlign = 'left';
  ctx.fillStyle = INK;
  ctx.font = 'bold 30px sans-serif';
  ctx.fillText('最近 14 天答题', 48, chartY);
  const frameY = chartY + 34;
  handFrame(ctx, 40, frameY, W - 80, 210);
  const max = Math.max(1, ...trend.map((t) => t.stat.answered));
  // 14 根柱子均分框内宽度（左右各留 30px 内边距），避免最后一根贴边溢出
  const barW = 30;
  const chartLeft = 70;
  const barGap = (W - 2 * chartLeft - barW * trend.length) / Math.max(1, trend.length - 1);
  const chartBottom = frameY + 195;
  trend.forEach((t, i) => {
    const answered = t.stat.answered;
    const h = Math.round((answered / max) * 130);
    const x = chartLeft + i * (barW + barGap);
    const rate = answered ? t.stat.correct / answered : 0;
    ctx.fillStyle = answered === 0 ? '#e6e4d8' : rate >= 0.8 ? MINT : rate >= 0.55 ? MUSTARD : OCHRE;
    roundRect(ctx, x, chartBottom - Math.max(h, 6), barW, Math.max(h, 6), 6);
    ctx.fill();
    ctx.fillStyle = MUTED;
    ctx.font = '17px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(t.label.split('/')[1], x + barW / 2, chartBottom + 22);
  });

  // 成长进度
  const growthY = 855;
  ctx.textAlign = 'left';
  ctx.fillStyle = INK;
  ctx.font = 'bold 30px sans-serif';
  ctx.fillText('成长进度', 48, growthY);
  handFrame(ctx, 40, growthY + 30, W - 80, 170);
  const bars: Array<[string, number, number, string]> = [
    ['阅读短文', summary.readCount, summary.readTotal, MINT],
    ['成就徽章', summary.badgeCount, summary.badgeTotal, MUSTARD],
    ['掌握错题', summary.mastered, Math.max(1, summary.mastered + 1), OCHRE]
  ];
  bars.forEach(([label, value, total, color], i) => {
    const y = growthY + 62 + i * 45;
    ctx.fillStyle = INK;
    ctx.font = '24px sans-serif';
    ctx.fillText(label, 66, y + 8);
    ctx.fillStyle = '#e6e4d8';
    roundRect(ctx, 230, y - 10, 380, 22, 11);
    ctx.fill();
    const pct = total > 0 ? Math.min(1, value / total) : 0;
    if (pct > 0) {
      ctx.fillStyle = color;
      roundRect(ctx, 230, y - 10, Math.max(20, 380 * pct), 22, 11);
      ctx.fill();
    }
    ctx.fillStyle = PRIMARY;
    ctx.font = 'bold 22px sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText(total ? `${value}/${total}` : String(value), W - 66, y + 8);
    ctx.textAlign = 'left';
  });

  // 页脚
  ctx.textAlign = 'center';
  ctx.fillStyle = MUTED;
  ctx.font = '22px sans-serif';
  ctx.fillText('每天进步一点点 · 英语勇士', W / 2, H - 56);

  return canvas.toDataURL('image/png');
}
