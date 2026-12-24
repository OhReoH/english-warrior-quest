/**
 * 儿童手绘风图标库（全部为内联 SVG，无外部依赖、无字体、无图片请求）。
 *
 * ⚠️ PATHS 由 tools/gen_icons.py 生成，请勿手改路径。要调整风格就改生成器里的
 *    BASE 几何或顶部的粗糙度旋钮，然后重跑：
 *      python3 tools/gen_icons.py
 *    核对形状还认不认得出：python3 tools/icons_ascii.py
 *
 * 风格是「小朋友画」而不是「矢量图」，靠这几条不规整特征：
 *   - 构图本身不规整：物件有大有小（±10%）、位置偏左偏右（±1.4）、整图歪 ±4°、
 *     竖边轻微错切；形状也刻意不对称（屋顶顶点偏左、奖杯双耳不等大、柱子宽窄不一）；
 *   - 圆其实是六七个顶点、每段半径不同的多边形，没有真正的圆弧（全库 0 条贝塞尔）；
 *   - 轮廓一笔到底、不闭合，收笔越过起点交叉（孩子停不住笔），续笔比主墨线淡；
 *   - 线条按概率在段中点折弯、顶点随机偏移：抖成「大折角」而不是高频手颤；
 *   - 色块与墨线同源但压不住：同一份轮廓先涂色再描线，色块额外偏移放大，
 *     所以颜色总是涂出界或留空隙；块内还有 1–3 条斜向蜡笔Scratch痕，比色块深一档；
 *   - 每条线粗细在基准 ±12% 浮动（笔压不均匀）。
 *   随机种子 = 图标名，所以每次生成结果完全一致。
 *
 * 墨线 #4f4c2e，蜡笔色块 赭黄 #d79a55 / 芥黄 #f2cf83 / 薄荷 #8ad4bc / 米白 #fdf8e9。
 * 用法：icon('home') 返回 <svg> 字符串，颜色全部走 CSS 变量（--hand-ink / --ic-*），
 * 因此同一份图标可以随界面状态（激活 / 未激活 / 主按钮反白）切换墨线与色块。
 */

export type IconName =
  | 'profile'
  | 'shop'
  | 'home'
  | 'ranking'
  | 'settings'
  | 'book'
  | 'sword'
  | 'magnifier'
  | 'shield'
  | 'bolt'
  | 'potion'
  | 'bubble'
  | 'speaker'
  | 'vibrate'
  | 'clock'
  | 'cube'
  | 'trash'
  | 'chart'
  | 'back'
  | 'check'
  | 'lock'
  | 'star'
  | 'pen'
  | 'plus'
  | 'flame'
  | 'flag'
  | 'bg-stage5'
  | 'bg-stage10'
  | 'bg-answer100'
  | 'bg-answer500'
  | 'bg-combo10'
  | 'bg-read10'
  | 'bg-readAll'
  | 'bg-review10'
  | 'bg-streak7'
  | 'bg-days30'
  | 'bg-heroesAll'
  | 'bg-slang'
  | 'bg-perfect'
  | 'bg-combo20'
  | 'bg-correct500'
  | 'bg-read20'
  | 'bg-review50'
  | 'bg-streak14'
  | 'bg-dailySlam'
  | 'bg-challenge'
  | 'bg-vocab'
  | 'bg-streak30'
  | 'bg-perfectWeek'
  | 'bg-constAll';

/** 道具 → 图标，商店 / 阅读 / 战斗道具栏共用。 */
export const ITEM_ICON: Record<string, IconName> = {
  hint: 'magnifier',
  shield: 'shield',
  double: 'bolt',
  heal: 'potion',
  translate: 'bubble',
};

const PATHS: Record<IconName, string> = {
  'profile': `
    <path class="ic-fill ic-fill--mint" opacity="0.91" d="M6.5 27.4L7.2 24.5L7.3 22.0L10.8 18.8L13.1 18.5L15.5 19.5L18.4 18.7L22.5 19.6L23.7 20.4L24.3 22.7L26.0 24.9L27.7 26.9Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.65" d="M7.6 28.3L18.9 20.4" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.56" d="M10.9 27.8L13.2 27.0L16.2 24.5L18.2 21.7L20.7 20.3" />
    <path class="ic-line" style="--w:2.36" d="M3.5 30.1L5.4 25.5L5.2 23.0L10.2 19.4L11.8 19.3L14.4 19.9L17.2 20.2L21.2 20.5L22.8 22.8L25.0 23.9L25.9 26.6L26.7 29.5" />
    <path class="ic-line ic-ghost" style="--w:1.8" d="M3.7 30.9L5.5 22.7L13.1 17.8" />
    <path class="ic-fill ic-fill--mustard" opacity="0.87" d="M23.0 12.4L19.9 18.6L17.5 18.8L14.0 19.9L11.5 17.4L10.2 13.5L9.9 9.4L17.1 8.8Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.54" d="M8.3 10.8L14.2 11.6L17.0 13.1L20.5 14.2" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.66" d="M10.2 15.6L11.8 17.2L13.0 17.6L14.8 17.9" />
    <path class="ic-line" style="--w:2.09" d="M23.7 8.6L19.2 15.8L12.1 18.2L10.6 15.5L8.3 13.4L8.4 10.4L9.1 6.6L18.8 6.8" />
    <path class="ic-line ic-ghost" style="--w:1.86" d="M22.5 10.2L20.5 14.2L19.3 15.9L7.9 20.3" />
    <path class="ic-line ic-line--hair" style="--w:1.6" d="M12.5 11.7L12.5 12.6L12.5 13.7" />
    <path class="ic-line ic-line--hair" style="--w:1.53" d="M17.1 12.4L16.6 13.0L16.8 14.1" />
    <path class="ic-line" style="--w:2.38" d="M10.9 15.0L13.0 16.0L14.1 17.0L15.3 16.0L16.4 15.9L18.6 13.8" />
  `,
  'shop': `
    <path class="ic-fill ic-fill--ochre" opacity="0.9" d="M8.4 14.5L15.6 15.1L23.5 15.2L21.7 22.5L20.7 28.3L13.9 28.6L7.2 27.1Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.28" d="M21.3 13.1L22.0 14.2L22.8 15.1L23.1 15.2L23.5 15.7" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.54" d="M12.0 12.8L14.3 15.0L16.7 17.3L22.8 22.1" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.72" d="M9.9 15.2L12.4 18.2L16.2 21.1L19.4 23.1L22.8 25.9" />
    <path class="ic-line" style="--w:2.03" d="M8.7 12.6L24.7 13.8L23.0 26.1L6.3 25.9" />
    <path class="ic-line ic-ghost" style="--w:1.72" d="M8.0 12.6L24.1 13.8L22.8 26.8" />
    <path class="ic-line" style="--w:1.87" d="M12.1 14.7L13.0 10.6L12.7 9.3L13.7 8.3L15.0 7.5L17.3 7.9L18.3 7.8L21.3 10.8L21.4 12.9L18.3 14.7" />
    <path class="ic-fill ic-fill--cream" opacity="0.93" d="M11.2 15.5L14.7 16.5L18.5 16.7L17.9 19.1L17.1 22.0L12.0 21.5Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.51" d="M15.0 23.0L17.8 21.7L18.9 21.3L20.2 19.8" />
    <path class="ic-line ic-line--hair" style="--w:1.57" d="M13.0 16.4L19.5 17.6L18.8 20.2L18.6 23.1L15.9 22.2L13.3 22.2" />
  `,
  'home': `
    <path class="ic-fill ic-fill--mustard" opacity="0.86" d="M5.0 16.8L13.0 17.0L22.5 16.0L22.7 22.8L21.9 28.2L13.2 28.2L5.2 27.7Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.3" d="M6.6 23.8L15.1 20.3L18.9 17.3L22.8 14.9" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.71" d="M12.8 26.9L14.7 24.4L17.6 22.8L21.0 21.5L23.9 20.5" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.63" d="M19.4 26.8L21.9 26.0L22.7 25.5L23.9 25.3" />
    <path class="ic-line" style="--w:2.05" d="M1.8 18.6L6.1 14.6L8.3 11.8L11.2 9.0L14.2 5.0L17.8 8.6L21.1 11.6L29.1 18.9" />
    <path class="ic-line" style="--w:1.93" d="M6.1 14.4L6.8 18.5L7.9 20.8L6.7 23.4L7.4 26.7L15.5 27.5L23.0 27.0L23.9 24.0L24.3 20.7L23.5 17.2L23.0 12.8" />
    <path class="ic-line ic-ghost" style="--w:1.66" d="M6.8 13.2L7.3 20.7L7.4 29.2" />
    <path class="ic-fill ic-fill--mint" opacity="0.93" d="M12.3 25.0L12.1 21.7L11.4 19.6L13.1 19.7L13.8 19.0L14.7 19.6L15.1 18.9L16.3 25.7Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.73" d="M13.3 26.2L15.7 24.2L18.2 22.5" />
    <path class="ic-line ic-line--hair" style="--w:1.67" d="M13.5 27.1L13.9 23.9L13.3 21.5L14.7 21.1L15.8 20.6L17.5 21.0L17.9 24.3L18.5 27.2" />
    <path class="ic-fill ic-fill--cream" opacity="0.93" d="M7.1 18.4L11.9 18.6L11.5 22.7L7.6 23.2Z" />
    <path class="ic-line ic-line--hair" style="--w:1.43" d="M8.3 17.8L12.4 17.0L13.2 21.4L9.1 22.0" />
  `,
  'ranking': `
    <path class="ic-fill ic-fill--mustard" opacity="0.88" d="M9.6 8.7L8.2 14.7L10.1 16.5L11.4 18.3L14.5 18.4L17.2 17.0L20.8 14.1L20.5 11.2L20.7 8.3Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.51" d="M17.4 7.4L20.6 7.7L22.7 9.2" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.89" d="M9.6 12.5L14.4 15.1L16.5 16.2L18.9 17.0" />
    <path class="ic-line ic-line--bold" style="--w:2.44" d="M7.8 7.9L13.0 7.3L16.7 7.6L23.5 7.7" />
    <path class="ic-line" style="--w:2.31" d="M10.6 6.6L10.5 10.4L10.4 12.5L11.8 15.2L13.2 17.4L14.9 17.2L16.3 17.3L19.3 16.2L20.3 14.0L22.2 12.0L20.6 10.0L20.1 5.0" />
    <path class="ic-line ic-ghost" style="--w:1.66" d="M10.2 6.1L10.4 12.8L11.9 14.8L14.1 18.3" />
    <path class="ic-line" style="--w:2.24" d="M12.2 9.1L9.1 8.6L6.7 9.4L8.5 13.3L14.2 14.9" />
    <path class="ic-line" style="--w:2.25" d="M18.9 8.3L23.5 8.6L23.4 10.7L24.2 12.6L22.3 13.7L20.0 13.7" />
    <path class="ic-line" style="--w:2.19" d="M16.0 15.6L16.5 18.1L16.5 19.3L16.4 23.8" />
    <path class="ic-fill ic-fill--ochre" opacity="0.89" d="M11.2 22.3L20.0 22.4L21.1 24.4L21.4 26.7L9.0 25.2Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.63" d="M11.1 21.5L13.9 23.4L17.7 25.4" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.43" d="M10.6 22.2L11.4 23.6L12.9 24.6L14.1 24.8L15.2 25.7" />
    <path class="ic-line ic-line--hair" style="--w:1.68" d="M13.0 21.1L16.4 21.6L20.4 21.7L21.5 23.3L22.2 25.7L10.2 25.1" />
  `,
  'settings': `
    <path class="ic-line" style="--w:2.25" d="M2.6 7.8L10.3 7.6L15.4 8.6L20.3 8.7L27.9 9.1" />
    <path class="ic-line" style="--w:2.06" d="M3.9 13.7L15.8 16.3L28.8 15.0" />
    <path class="ic-line" style="--w:2.36" d="M4.1 23.9L10.1 22.4L14.6 23.2L27.0 22.6" />
    <path class="ic-fill ic-fill--ochre" opacity="0.87" d="M13.4 6.0L12.5 7.3L11.9 8.4L9.6 9.7L7.4 9.8L7.4 8.2L6.1 6.3L5.9 3.4L8.2 2.8L11.4 3.1Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.72" d="M7.3 9.6L10.9 7.8L13.4 5.9" />
    <path class="ic-line" style="--w:2.09" d="M15.1 6.8L12.9 10.1L10.3 10.7L8.8 11.0L7.7 9.9L7.4 9.4L8.5 4.7L10.3 4.8L14.0 6.2" />
    <path class="ic-line ic-ghost" style="--w:1.51" d="M15.8 6.2L12.4 10.7L10.5 11.3L6.3 11.6" />
    <path class="ic-fill ic-fill--mint" opacity="0.94" d="M24.7 15.0L23.6 15.0L21.5 16.0L20.5 16.3L18.8 15.9L18.4 12.4L21.5 10.0L25.1 12.0Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.84" d="M18.5 18.5L20.5 17.4L22.0 16.9L22.6 15.7L24.0 14.7" />
    <path class="ic-line" style="--w:1.94" d="M26.4 15.4L22.0 17.4L20.8 18.9L18.3 16.5L18.1 14.7L18.2 13.7L19.3 13.0L20.2 11.9L24.4 13.9" />
    <path class="ic-line ic-ghost" style="--w:1.65" d="M25.8 14.8L20.5 18.7L19.7 17.4L16.7 15.2" />
    <path class="ic-fill ic-fill--mustard" opacity="0.92" d="M17.7 18.8L16.6 20.8L16.4 22.4L15.4 24.1L14.3 25.2L10.7 23.4L10.4 21.6L10.3 18.9L13.8 18.0Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.36" d="M10.7 19.2L12.8 20.1L14.7 21.8L15.7 23.3L18.6 23.6" />
    <path class="ic-line" style="--w:2.17" d="M18.5 19.1L18.3 24.2L16.4 25.8L14.7 27.5L12.4 23.8L11.4 21.6L10.9 19.7L16.5 18.7" />
    <path class="ic-line ic-ghost" style="--w:1.6" d="M17.3 19.1L18.5 22.7L18.3 23.9L16.7 25.9L13.4 27.2" />
  `,
  'book': `
    <path class="ic-fill ic-fill--cream" opacity="0.91" d="M5.1 6.8L12.3 8.2L14.2 9.0L15.1 9.8L18.7 6.6L22.6 8.0L25.7 8.5L26.0 13.6L28.0 17.7L27.2 21.7L25.4 26.7L23.8 25.4L19.8 25.1L16.7 26.4L13.6 25.5L9.8 25.1Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.47" d="M16.9 9.8L19.8 11.9L22.9 14.1L25.8 16.5L28.0 19.2" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.81" d="M7.5 12.8L16.4 19.8L20.7 23.9L25.7 26.8" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.53" d="M10.5 23.9L12.9 24.3L14.7 27.2" />
    <path class="ic-fill ic-fill--mustard" opacity="0.55" d="M14.2 8.4L18.0 7.2L24.1 8.2L24.9 12.7L25.5 18.4L25.3 21.8L25.9 25.6L23.1 25.5L20.1 24.8L16.9 26.6L15.2 27.4Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.59" d="M17.9 9.6L20.0 10.7L23.0 12.0L27.3 13.5" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.44" d="M15.7 23.2L19.2 24.7L22.0 26.3" />
    <path class="ic-line" style="--w:2.18" d="M5.6 10.4L10.3 10.0L13.9 8.5L17.3 10.4L20.3 8.7L26.3 9.3L28.0 19.2L26.9 23.5L25.9 27.6L22.1 26.0L17.3 27.7L14.7 26.6L9.4 25.8" />
    <path class="ic-line ic-ghost" style="--w:1.74" d="M5.0 10.0L10.8 9.2L14.0 8.4L15.5 9.5L17.6 10.6L23.1 5.9" />
    <path class="ic-line" style="--w:2.16" d="M17.3 9.6L17.2 14.8L16.8 18.8L17.1 23.3L17.8 29.2" />
    <path class="ic-line ic-line--hair" style="--w:1.48" d="M9.7 13.4L11.0 12.8L12.8 12.6L15.2 13.5" />
    <path class="ic-line ic-line--hair" style="--w:1.62" d="M9.5 17.1L12.2 16.3L14.3 17.3" />
    <path class="ic-line ic-line--hair" style="--w:1.52" d="M19.1 14.0L22.0 13.1L23.4 13.3L24.8 13.5" />
  `,
  'sword': `
    <path class="ic-fill ic-fill--cream" opacity="0.86" d="M16.9 3.1L18.4 5.2L19.6 6.9L21.3 12.4L19.9 16.3L17.5 15.2L16.0 15.9L14.7 12.9L14.7 11.6L13.6 9.1L14.2 8.0Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.16" d="M14.2 5.3L15.8 5.6L17.9 6.8" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.35" d="M13.1 12.6L14.6 13.1L15.9 13.7L19.6 14.9" />
    <path class="ic-line" style="--w:2.08" d="M12.1 2.5L17.2 5.5L19.2 7.1L19.6 12.0L17.4 16.5L15.1 17.8L14.0 11.6L14.3 9.3L14.2 5.4" />
    <path class="ic-line ic-ghost" style="--w:1.53" d="M11.4 2.5L16.8 5.4L19.1 7.2L20.1 13.8" />
    <path class="ic-fill ic-fill--mint" opacity="0.9" d="M6.7 16.6L11.2 15.5L14.2 15.4L16.9 14.8L20.5 15.8L23.3 16.0L22.2 20.6L20.2 20.1L17.0 19.6L12.9 20.3L9.8 20.8L7.7 20.7Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.3" d="M8.8 20.0L11.8 18.0L12.8 17.3L13.8 17.2" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.6" d="M12.3 21.4L20.7 16.7" />
    <path class="ic-line" style="--w:2.39" d="M6.8 18.2L11.1 17.3L13.1 17.2L18.7 17.4L23.8 17.7L22.9 21.5L20.7 21.7L19.0 21.1L13.4 20.9L7.9 23.5" />
    <path class="ic-line ic-ghost" style="--w:1.78" d="M5.3 16.8L10.9 17.8L13.1 17.1L16.1 17.0L20.5 18.8" />
    <path class="ic-fill ic-fill--ochre" opacity="0.94" d="M16.2 24.5L19.6 23.7L20.2 26.4L20.2 29.1L18.0 27.6L15.2 28.1Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.32" d="M13.9 24.4L15.9 24.5L19.3 26.2" />
    <path class="ic-line" style="--w:1.96" d="M12.9 22.2L18.4 22.3L18.3 26.1L13.2 27.1" />
    <path class="ic-line ic-ghost" style="--w:1.9" d="M12.1 23.1L16.4 22.2L18.7 22.2L18.6 23.9L18.0 27.6" />
  `,
  'magnifier': `
    <path class="ic-fill ic-fill--mint" opacity="0.95" d="M18.4 12.7L16.1 14.1L16.1 16.9L10.2 20.7L6.7 16.8L2.5 11.5L8.3 7.2L15.5 7.7Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.37" d="M9.0 8.5L13.7 12.1L17.0 13.3L19.1 15.1" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.18" d="M5.6 11.5L8.0 12.9L11.6 15.2L17.5 19.2" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.35" d="M5.3 14.8L7.8 16.2L10.2 17.9L12.1 19.6L14.2 21.1" />
    <path class="ic-line" style="--w:2.37" d="M21.9 9.9L16.3 17.5L13.2 21.1L9.2 19.8L6.9 17.5L5.7 14.8L4.6 11.8L10.3 8.4L13.1 9.3L16.2 8.3" />
    <path class="ic-line ic-ghost" style="--w:1.68" d="M22.1 10.9L16.9 17.6L10.7 22.5" />
    <path class="ic-line ic-line--bold" style="--w:2.47" d="M17.5 18.7L19.2 21.3L20.1 23.0L20.9 23.9L22.0 24.9L25.2 29.0" />
    <path class="ic-line ic-line--hair" style="--w:1.46" d="M9.5 11.8L11.1 11.6L12.6 11.6L13.9 11.9" />
  `,
  'shield': `
    <path class="ic-fill ic-fill--mint" opacity="0.93" d="M14.7 5.8L20.3 7.6L24.0 7.3L25.4 9.5L25.4 13.2L21.1 21.7L14.1 29.6L10.9 26.0L7.8 21.8L5.6 17.7L4.4 12.4L3.4 10.1L3.0 8.3L5.5 8.6L8.3 9.1Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.24" d="M12.5 5.1L19.7 8.4L26.0 11.1" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.81" d="M9.7 6.4L18.0 10.7L21.5 12.4L26.4 13.8" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.16" d="M5.3 8.5L15.3 12.2L19.8 14.5L24.5 16.4" />
    <path class="ic-line" style="--w:2.29" d="M14.4 4.8L23.5 7.2L24.9 5.4L25.3 8.4L24.9 12.0L22.6 16.4L21.2 21.1L18.1 24.3L15.7 27.4L12.2 23.7L8.9 20.8L5.1 12.5L5.0 10.0L6.2 7.1L10.1 8.7" />
    <path class="ic-line ic-ghost" style="--w:1.67" d="M14.5 5.6L19.6 6.5L23.4 7.0L24.2 6.6L25.8 2.2" />
    <path class="ic-line ic-line--bold" style="--w:2.31" d="M16.1 8.1L15.3 15.5L15.0 22.2" />
    <path class="ic-line ic-line--bold" style="--w:2.57" d="M9.5 14.3L13.1 14.9L15.9 15.0L21.1 14.0" />
  `,
  'bolt': `
    <path class="ic-fill ic-fill--mustard" opacity="0.87" d="M16.1 3.5L14.4 7.7L11.2 11.7L9.3 15.3L7.7 19.4L10.6 18.2L12.5 18.4L11.9 21.0L11.1 23.9L10.2 31.0L12.1 27.4L14.6 23.9L17.5 20.5L20.5 16.6L14.8 17.0L15.8 8.5Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.7" d="M11.5 11.0L13.3 11.4L14.1 11.5L16.5 12.2" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.46" d="M9.2 15.4L10.3 15.8L11.5 16.0L12.3 16.8L12.3 16.7" />
    <path class="ic-line" style="--w:2.05" d="M18.3 1.0L15.4 6.4L13.6 9.5L8.4 16.0L14.5 17.2L13.5 20.3L13.0 23.3L12.4 25.4L11.1 28.7L14.1 25.2L16.0 22.5L18.7 18.6L20.1 15.4L16.3 15.0L16.6 4.5" />
    <path class="ic-line ic-ghost" style="--w:1.75" d="M18.4 0.4L15.8 6.5L13.7 9.3L11.2 13.0L8.7 16.0L16.8 17.5" />
  `,
  'potion': `
    <path class="ic-fill ic-fill--mint" opacity="0.87" d="M10.8 7.8L9.8 8.7L8.6 10.0L7.2 13.9L5.9 17.6L7.3 24.0L15.3 27.1L22.1 25.0L22.9 17.7L21.6 15.5L19.7 13.0L17.7 11.1L15.9 7.9Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.57" d="M11.5 10.8L13.0 10.0L14.9 8.6" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.62" d="M7.8 17.2L10.8 15.7L13.8 13.0L19.8 10.0" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.31" d="M7.2 22.2L14.3 17.5L18.1 15.7L21.6 13.5" />
    <path class="ic-line" style="--w:2.26" d="M13.9 7.2L11.7 10.4L10.3 11.8L8.9 14.3L7.9 16.8L7.1 18.0L8.0 19.4L8.7 23.2L10.4 25.3L16.6 27.8L19.0 26.8L22.9 25.9L25.4 20.2L21.5 13.6L17.5 7.0" />
    <path class="ic-line ic-ghost" style="--w:1.56" d="M14.1 7.0L10.2 12.2L7.2 16.1L7.7 18.2L8.0 21.6" />
    <path class="ic-fill ic-fill--ochre" opacity="0.91" d="M13.4 4.2L18.1 5.0L20.8 6.0L20.5 8.4L20.7 11.3L18.7 10.5L16.2 9.1L14.3 9.6Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.7" d="M12.0 6.3L15.8 8.1L19.4 8.8" />
    <path class="ic-line ic-line--hair" style="--w:1.34" d="M12.2 3.0L14.6 3.1L17.3 3.1L19.7 4.2L18.5 9.2L16.8 8.8L14.8 8.0L13.6 7.8L12.7 8.6" />
    <path class="ic-line ic-line--hair" style="--w:1.36" d="M13.8 19.9L13.3 20.6L12.7 21.1L11.8 20.6L10.9 20.3L11.1 18.4L12.1 18.4L13.1 18.4" />
    <path class="ic-line ic-line--hair" style="--w:1.46" d="M21.3 22.5L20.6 24.8L17.7 25.0L17.5 23.9L17.3 22.3L18.3 21.8L18.8 21.2" />
  `,
  'bubble': `
    <path class="ic-fill ic-fill--mint" opacity="0.94" d="M5.0 14.0L5.1 10.5L8.6 7.5L11.5 8.6L13.3 8.7L14.7 9.5L17.1 9.0L18.8 10.6L20.5 11.7L19.1 13.8L18.4 15.6L17.5 17.4L13.6 18.3L10.3 17.8L6.9 19.7L3.4 22.3L7.5 15.9L7.3 15.2L5.7 14.6Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.71" d="M8.6 8.1L14.3 11.7L19.6 15.3" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.76" d="M7.4 8.8L13.7 11.7L16.5 13.8L19.6 15.6" />
    <path class="ic-line" style="--w:2.02" d="M5.0 13.1L6.9 11.0L7.4 9.6L10.1 7.1L13.9 8.2L18.0 7.8L21.3 9.6L21.7 11.8L20.9 13.0L20.2 14.1L18.9 15.5L15.3 16.4L13.6 17.6L11.5 17.4L8.6 18.3L5.9 19.1L7.5 18.3L9.0 16.0L8.8 14.9L6.1 13.8" />
    <path class="ic-line ic-ghost" style="--w:1.75" d="M5.3 14.0L7.4 9.5L10.3 7.2L17.2 9.4" />
    <path class="ic-line ic-line--bold" style="--w:2.93" d="M9.2 16.6L8.9 13.9L9.4 12.7L9.9 11.4L10.3 10.2L10.9 11.6L11.5 13.0L11.8 13.8L11.9 16.4" />
    <path class="ic-line ic-line--bold" style="--w:2.68" d="M7.8 14.6L12.8 12.2" />
    <path class="ic-fill ic-fill--cream" opacity="0.86" d="M21.4 22.9L21.8 21.9L21.9 20.7L24.7 19.0L26.7 21.0L27.6 20.7L28.6 21.4L28.3 24.0L27.5 24.5L26.4 25.0L25.1 24.0L23.6 25.0L22.5 26.5L21.2 27.6L23.2 24.3L22.0 24.3L22.1 23.5Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.42" d="M21.1 17.7L22.8 18.8L23.6 21.0L27.3 23.2" />
    <path class="ic-line" style="--w:2.01" d="M19.8 23.6L20.7 18.1L22.7 17.7L24.6 18.6L26.2 18.5L27.5 19.9L27.5 21.8L26.6 22.9L25.1 23.1L23.7 23.4L22.7 23.4L19.4 26.1L20.1 24.8L21.2 23.0L21.3 21.9L19.6 21.1" />
    <path class="ic-line ic-ghost" style="--w:1.89" d="M19.5 22.5L20.7 19.5L20.8 18.2L23.1 17.5L24.5 18.2L25.8 18.3L26.9 19.1L28.9 21.7" />
  `,
  'speaker': `
    <path class="ic-fill ic-fill--ochre" opacity="0.91" d="M8.2 14.1L12.4 15.3L15.9 12.6L18.6 10.3L21.0 10.9L22.5 11.2L20.9 26.2L20.2 27.1L19.8 26.1L12.5 19.3L7.9 20.5Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.47" d="M12.0 20.4L16.6 17.0L18.8 14.9L21.2 13.5" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.37" d="M14.4 22.0L16.0 21.6L17.5 19.8L19.3 18.2L20.3 16.2" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.29" d="M16.6 25.3L20.3 22.4" />
    <path class="ic-line" style="--w:2.37" d="M5.1 13.1L12.2 13.6L18.7 9.3L20.4 9.6L19.8 24.7L18.1 25.1L11.6 19.7L4.2 19.5" />
    <path class="ic-line ic-ghost" style="--w:1.72" d="M4.9 13.7L12.8 13.3L15.2 11.6L20.4 7.7" />
    <path class="ic-line" style="--w:2.38" d="M22.8 11.1L24.5 14.2L25.4 15.7L24.9 19.5L23.6 21.2L22.0 24.1" />
    <path class="ic-line ic-line--hair" style="--w:1.4" d="M26.1 11.0L27.5 12.9L28.4 15.1L27.7 20.9L26.4 22.5L25.1 24.9" />
  `,
  'vibrate': `
    <path class="ic-fill ic-fill--cream" opacity="0.9" d="M11.2 0.9L16.0 1.3L20.7 0.9L21.8 1.3L23.1 2.1L24.3 3.8L24.7 5.3L26.0 23.4L23.0 25.7L17.8 25.7L15.0 25.0L12.5 24.4L11.0 21.1L11.1 4.9Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.47" d="M9.8 10.6L16.4 13.0L23.9 16.3" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.16" d="M9.7 13.3L17.0 15.9L20.6 16.9L24.0 19.0" />
    <path class="ic-line" style="--w:2.13" d="M9.4 3.6L15.2 2.9L18.7 2.7L21.9 4.8L21.9 5.8L23.7 7.5L24.0 15.9L23.4 23.7L22.0 24.8L21.7 26.4L18.7 27.1L15.4 26.9L13.9 26.0L11.5 25.7L10.2 22.8L9.5 3.4" />
    <path class="ic-line ic-ghost" style="--w:1.85" d="M9.9 4.0L18.7 2.1L20.8 3.3L22.9 5.7" />
    <path class="ic-fill ic-fill--mustard" opacity="0.93" d="M14.4 14.1L18.1 14.2L21.6 14.0L21.4 16.7L20.8 20.1L15.3 18.8Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.9" d="M17.3 17.4L17.5 17.3L18.5 16.9L19.7 16.7" />
    <path class="ic-line" style="--w:2.32" d="M8.9 8.4L6.4 12.6L6.0 14.9L6.2 17.4L8.7 21.4" />
    <path class="ic-line" style="--w:2.35" d="M24.0 9.5L27.6 12.6L27.3 14.8L26.8 17.2L24.4 22.1" />
    <path class="ic-line ic-line--hair" style="--w:1.57" d="M4.9 11.5L4.5 12.6L4.3 13.8L4.2 14.9L4.4 16.1" />
    <path class="ic-line ic-line--hair" style="--w:1.43" d="M28.1 13.0L28.2 13.8L28.7 14.3L28.9 15.2L28.3 16.5" />
  `,
  'clock': `
    <path class="ic-fill ic-fill--cream" opacity="0.93" d="M28.0 14.7L24.1 23.1L17.7 27.2L14.4 25.2L12.9 23.3L10.4 19.7L8.5 15.8L11.9 13.6L15.1 10.3L18.8 10.9L21.9 10.9Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.67" d="M9.8 12.6L11.8 11.2L13.9 10.3L18.8 8.4" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.32" d="M7.4 14.9L11.2 13.1L14.5 11.5L21.9 8.1" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.72" d="M10.8 20.9L18.2 17.3L26.2 12.8" />
    <path class="ic-line" style="--w:2.03" d="M28.7 10.4L22.9 20.4L17.0 25.2L10.4 21.2L7.8 15.6L14.4 9.0L17.9 9.6L24.9 9.0" />
    <path class="ic-line ic-ghost" style="--w:1.76" d="M28.3 11.6L25.7 16.8L23.4 19.9L20.4 23.0L14.5 26.6" />
    <path class="ic-line ic-line--bold" style="--w:2.84" d="M18.5 10.5L17.4 12.7L17.6 14.5L17.0 15.6L16.6 16.3L18.2 17.2L19.8 17.8L20.5 18.5L22.2 20.5" />
    <path class="ic-line ic-line--hair" style="--w:1.35" d="M14.8 4.3L15.2 5.0L15.3 5.6L16.6 7.3" />
    <path class="ic-line ic-line--hair" style="--w:1.47" d="M21.2 4.8L20.9 6.1L20.4 6.8L19.9 8.0" />
  `,
  'cube': `
    <path class="ic-fill ic-fill--mustard" opacity="0.93" d="M14.4 4.6L19.2 8.2L24.2 11.2L14.1 15.1L8.5 12.6L3.5 8.6Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.46" d="M7.8 10.6L11.4 8.8L14.7 8.3L18.1 7.6L21.0 6.5" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.25" d="M10.0 11.3L13.9 11.1L17.0 9.2L19.2 8.8L22.7 8.1" />
    <path class="ic-fill ic-fill--cream" opacity="0.91" d="M3.5 7.7L7.6 11.2L12.1 14.0L13.4 19.0L13.7 22.7L5.5 18.2Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.71" d="M5.1 13.9L7.4 14.7L9.8 14.9L12.0 16.0L14.9 17.0" />
    <path class="ic-fill ic-fill--mint" opacity="0.95" d="M26.5 9.6L16.0 12.1L16.3 23.4L21.7 21.6L27.4 20.0Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.59" d="M20.5 11.8L22.8 13.4L25.2 13.1" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.29" d="M14.9 18.9L20.2 20.6L22.1 20.3L24.7 21.6" />
    <path class="ic-line" style="--w:2.37" d="M13.2 2.3L25.5 9.4L24.6 14.6L24.6 20.4L19.1 22.2L14.9 25.2L11.0 21.9L5.5 18.9L5.8 14.5L5.8 6.9" />
    <path class="ic-line ic-ghost" style="--w:1.9" d="M12.9 1.9L20.5 6.8L25.2 9.5L24.0 23.5" />
    <path class="ic-line" style="--w:2.08" d="M4.4 7.7L10.8 11.4L15.1 14.6L20.0 12.6L25.4 8.6" />
    <path class="ic-line" style="--w:2.34" d="M14.7 13.2L15.0 17.2L14.8 20.2L14.7 23.1L14.9 27.9" />
  `,
  'trash': `
    <path class="ic-fill ic-fill--ochre" opacity="0.91" d="M5.2 8.6L13.0 9.7L22.5 9.6L21.4 17.5L21.3 26.7L14.5 25.9L6.5 25.6Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.33" d="M6.8 14.5L8.6 11.9L9.2 11.0L10.8 10.7" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.41" d="M6.3 16.4L9.9 13.0L13.3 10.7" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.5" d="M8.0 26.7L15.1 19.7L23.4 13.5" />
    <path class="ic-line" style="--w:2.16" d="M3.6 10.1L15.1 10.8L23.8 10.5L22.4 28.4L15.6 26.4L5.4 26.2" />
    <path class="ic-line ic-ghost" style="--w:1.58" d="M2.5 10.2L23.7 10.5L22.5 29.6" />
    <path class="ic-line ic-line--bold" style="--w:2.63" d="M0.2 8.7L8.7 8.4L15.0 8.0L27.7 10.0" />
    <path class="ic-line" style="--w:2.22" d="M11.0 9.5L11.4 6.0L14.2 5.5L16.1 6.1L17.6 6.8L17.4 7.8L16.6 10.6" />
    <path class="ic-line ic-line--hair" style="--w:1.61" d="M11.1 13.6L11.8 18.9L12.7 23.8" />
    <path class="ic-line ic-line--hair" style="--w:1.46" d="M18.2 14.4L16.8 23.1" />
  `,
  'chart': `
    <path class="ic-fill ic-fill--mint" opacity="0.87" d="M3.0 27.2L3.4 23.2L4.3 18.4L8.7 17.9L6.6 22.5L7.0 27.1Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.53" d="M3.7 18.1L5.6 18.4L6.8 18.8L8.3 19.6L9.7 21.3" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.16" d="M3.9 22.8L6.7 23.0L8.1 24.4" />
    <path class="ic-line" style="--w:1.95" d="M4.4 27.3L4.6 21.2L6.0 17.2L9.7 16.1L7.9 25.9" />
    <path class="ic-line ic-ghost" style="--w:1.66" d="M4.1 27.5L5.4 17.0L8.0 17.1L11.6 15.6" />
    <path class="ic-fill ic-fill--mustard" opacity="0.95" d="M13.0 27.4L13.9 10.0L16.3 9.3L19.0 9.7L17.4 27.3Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.72" d="M11.2 9.4L12.9 10.7L14.5 11.1L16.0 11.7L17.7 12.8" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.65" d="M11.5 14.5L13.0 15.2L14.2 16.9L15.5 17.2L16.8 17.8" />
    <path class="ic-line" style="--w:2.14" d="M10.1 26.8L13.2 9.6L17.2 9.6L16.4 17.9L15.3 27.6" />
    <path class="ic-line ic-ghost" style="--w:1.79" d="M10.4 27.5L11.7 17.5L12.8 10.3L15.0 9.7L19.4 9.3" />
    <path class="ic-fill ic-fill--ochre" opacity="0.87" d="M17.3 23.4L18.8 12.0L23.2 11.2L22.1 18.2L21.3 24.0Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.53" d="M19.5 14.2L21.3 15.4L23.8 16.3" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.72" d="M17.7 23.0L20.9 22.9L24.4 23.7" />
    <path class="ic-line" style="--w:2.31" d="M17.2 26.3L18.9 19.5L20.2 14.0L21.7 14.0L23.7 13.5L23.1 19.3L23.9 26.1" />
    <path class="ic-line ic-ghost" style="--w:1.52" d="M17.3 27.3L19.1 19.2L20.3 14.2L26.3 13.7" />
    <path class="ic-line ic-line--bold" style="--w:2.89" d="M-0.4 25.9L7.4 25.2L12.8 24.7L31.4 26.5" />
  `,
  'back': `
    <path class="ic-line ic-line--bold" style="--w:2.86" d="M30.5 15.4L24.9 17.0L21.9 18.8L16.1 17.5L13.4 18.3L9.3 17.4" />
    <path class="ic-line ic-line--bold" style="--w:2.67" d="M21.3 8.7L16.4 11.9L14.4 14.1L10.4 18.2L11.7 20.3L12.8 20.9L19.9 25.8" />
  `,
  'check': `
    <path class="ic-line ic-line--bold" style="--w:2.54" d="M5.4 13.7L8.5 19.8L10.4 20.9L11.5 22.2L12.5 22.8L12.3 23.3L16.1 19.0L20.9 12.9L28.1 6.4" />
  `,
  'lock': `
    <path class="ic-line" style="--w:2.03" d="M13.7 16.2L11.6 9.5L14.7 9.3L17.1 8.6L19.2 9.7L20.6 10.5L19.1 15.6" />
    <path class="ic-fill ic-fill--ochre" opacity="0.87" d="M11.7 13.4L17.9 13.0L23.5 12.5L24.2 16.4L24.5 19.1L22.8 24.2L11.8 23.1L11.2 20.6L11.6 18.5Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.42" d="M18.4 14.2L20.7 15.6L23.0 16.6" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.74" d="M11.0 14.3L23.0 20.2" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.28" d="M8.4 20.2L11.7 22.2L14.3 23.4L16.7 24.6L19.8 25.6" />
    <path class="ic-line" style="--w:2.37" d="M6.0 15.0L15.5 14.5L23.0 14.7L22.7 20.0L21.9 22.9L21.4 25.6L8.7 25.0L9.0 22.3L9.7 17.5" />
    <path class="ic-line ic-ghost" style="--w:1.93" d="M6.6 14.8L23.2 14.5L22.6 17.9L21.4 22.0" />
    <path class="ic-line ic-line--bold" style="--w:2.66" d="M16.3 15.5L16.3 19.6L16.3 20.7L16.0 23.6" />
  `,
  'star': `
    <path class="ic-fill ic-fill--mustard" opacity="0.86" d="M14.9 7.2L18.9 10.8L22.6 12.3L26.7 13.7L23.5 16.0L21.0 18.0L21.0 23.7L18.3 23.9L15.8 23.1L12.8 24.7L8.8 26.2L9.9 23.0L11.9 19.2L6.4 13.4L13.5 12.3Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.78" d="M12.4 12.0L22.3 16.9" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.28" d="M9.2 12.3L12.3 13.4L15.9 15.8L19.0 17.2L22.2 19.5" />
    <path class="ic-line" style="--w:1.88" d="M16.5 4.4L18.5 8.5L21.3 11.6L26.8 13.6L24.4 15.7L22.4 19.1L21.9 24.0L18.5 23.2L15.6 22.2L13.2 22.9L10.7 22.8L13.2 18.4L8.2 13.6L15.4 10.1" />
    <path class="ic-line ic-ghost" style="--w:1.75" d="M15.0 3.0L18.9 8.7L20.8 11.5L26.2 13.4L20.0 22.2" />
  `,
  'pen': `
    <path class="ic-fill ic-fill--mustard" opacity="0.94" d="M8.2 25.4L12.1 15.9L16.8 8.1L21.5 9.7L17.0 19.3L11.2 27.2L6.3 27.8Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.87" d="M17.1 9.9L18.7 7.9L19.7 7.3L20.4 7.5" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.36" d="M14.3 13.9L16.8 12.9L18.7 11.5L20.3 10.1L22.5 8.3" />
    <path class="ic-line" style="--w:2.35" d="M9.3 25.0L14.5 15.4L18.7 6.4L21.1 7.9L23.0 8.5L18.0 17.2L13.2 25.1L11.1 24.9L7.6 25.0" />
    <path class="ic-line ic-ghost" style="--w:1.66" d="M7.3 26.9L14.1 15.0L18.6 6.7L24.9 10.7" />
    <path class="ic-fill ic-fill--ochre" opacity="0.91" d="M21.3 7.0L24.8 8.5L25.5 6.7L26.8 5.0Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.6" d="M20.9 7.4L22.9 7.0L23.3 6.3L24.8 6.8" />
    <path class="ic-line" style="--w:2.23" d="M18.9 6.0L24.2 7.8L24.4 5.6L26.0 1.9" />
    <path class="ic-fill ic-fill--mint" opacity="0.89" d="M7.8 25.5L5.3 28.3L4.8 28.2L3.6 27.8L5.1 23.5Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.21" d="M5.9 23.2L6.5 23.6L6.5 24.5L7.8 25.4L8.2 25.0" />
    <path class="ic-line" style="--w:2.24" d="M8.7 22.8L7.7 25.6L4.6 25.7L5.1 24.4L5.7 22.0" />
    <path class="ic-line ic-ghost" style="--w:1.93" d="M10.7 22.5L8.2 24.9L7.6 25.8L5.9 25.6L3.2 25.2" />
    <path class="ic-line ic-line--hair" style="--w:1.52" d="M13.7 14.9L17.0 16.6" />
  `,
  'plus': `
    <path class="ic-line ic-line--bold" style="--w:2.35" d="M5.6 17.2L30.0 14.5" />
    <path class="ic-line ic-line--bold" style="--w:2.79" d="M15.8 2.9L20.9 28.1" />
  `,
  'flame': `
    <path class="ic-fill ic-fill--ochre" opacity="0.91" d="M18.7 0.4L20.7 5.3L24.5 8.6L23.1 9.1L22.4 11.1L25.2 12.8L27.0 14.4L26.9 18.5L25.9 21.5L19.9 25.3L16.9 24.1L12.3 22.4L11.2 18.3L9.3 16.2L14.6 13.7L14.2 9.7L14.9 5.5Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.66" d="M9.4 15.7L12.7 14.0L15.9 12.5L22.0 7.9" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.2" d="M9.1 21.4L16.6 18.4L22.8 12.7" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.7" d="M10.9 24.7L18.0 20.2L21.1 17.1L25.0 14.7" />
    <path class="ic-line" style="--w:2.09" d="M15.0 2.3L19.7 5.8L23.1 9.6L21.9 13.2L26.1 15.0L23.1 21.7L20.5 23.8L18.0 26.2L10.1 24.5L8.7 17.6L11.8 15.5L13.4 13.1L12.5 10.8L11.8 5.6" />
    <path class="ic-line ic-ghost" style="--w:1.71" d="M14.3 2.3L22.9 9.1L22.0 10.8L21.1 13.0L27.6 15.9" />
    <path class="ic-fill ic-fill--mustard" opacity="0.91" d="M19.1 11.3L21.0 15.0L20.4 18.3L18.7 20.6L17.3 19.2L14.6 17.4L15.4 15.5L14.9 13.8Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.64" d="M13.1 17.4L14.7 18.6L16.0 18.3L17.0 19.8L18.7 19.7" />
    <path class="ic-line" style="--w:2.01" d="M16.8 11.8L17.7 14.6L19.1 16.6L17.1 22.0L15.3 21.0L13.0 19.3L15.1 14.8" />
  `,
  'flag': `
    <path class="ic-line ic-line--bold" style="--w:2.5" d="M11.2 2.8L11.9 28.5" />
    <path class="ic-fill ic-fill--mint" opacity="0.93" d="M10.6 5.0L17.4 5.3L23.4 7.2L21.0 9.9L19.7 13.8L22.3 16.7L10.2 12.4Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.35" d="M13.6 6.6L18.1 10.3L24.3 12.8" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.5" d="M11.0 8.8L15.1 11.2L18.2 13.2L21.3 16.2L25.4 18.0" />
    <path class="ic-line" style="--w:1.95" d="M10.8 7.1L19.1 7.5L25.8 8.6L23.0 14.2L23.9 15.4L24.3 16.6L10.3 14.8" />
    <path class="ic-line ic-ghost" style="--w:1.86" d="M11.3 6.4L19.0 8.1L25.4 8.3L23.4 16.0" />
  `,
  'bg-stage5': `
    <path class="ic-line ic-line--bold" style="--w:2.5" d="M9.7 4.7L10.9 17.5L11.9 30.7" />
    <path class="ic-fill ic-fill--mint" opacity="0.93" d="M10.2 5.2L23.8 7.6L20.6 12.6L22.2 16.6L9.5 14.2Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.19" d="M11.8 7.5L14.3 9.4L16.8 11.2L19.7 11.4L22.8 12.5" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.54" d="M11.0 10.7L17.2 14.3L20.6 15.8L24.0 17.3" />
    <path class="ic-line" style="--w:2.26" d="M9.4 5.8L24.7 9.8L23.1 11.7L21.4 14.5L21.6 16.1L23.9 17.9L11.5 15.1" />
    <path class="ic-line ic-ghost" style="--w:1.87" d="M9.5 6.5L24.6 9.5L22.4 11.9L19.6 17.2" />
    <path class="ic-fill ic-fill--mustard" opacity="0.88" d="M16.9 12.3L17.0 13.4L17.1 14.4L16.0 14.5L14.6 15.0L14.0 14.0L13.5 13.7L14.2 11.5L15.0 11.6L15.7 11.2Z" />
  `,
  'bg-stage10': `
    <path class="ic-fill ic-fill--mustard" opacity="0.9" d="M6.4 21.0L7.0 14.2L8.2 7.7L10.1 11.4L12.3 14.5L15.3 6.4L18.2 10.7L21.1 13.5L25.8 9.5L27.6 21.5Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.33" d="M4.1 20.7L9.4 19.5L14.7 17.5L25.4 14.0" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.75" d="M5.9 22.2L10.9 20.6L15.4 18.3L25.8 15.8" />
    <path class="ic-line" style="--w:2.21" d="M5.2 22.8L5.4 10.1L10.0 16.4L12.5 11.6L15.4 7.8L18.1 12.0L19.6 16.3L23.6 9.4L24.9 25.5" />
    <path class="ic-line ic-ghost" style="--w:1.58" d="M4.7 23.2L5.7 9.5L10.6 18.5" />
    <path class="ic-fill ic-fill--ochre" opacity="0.94" d="M4.1 22.4L23.5 24.9L22.6 27.6L13.3 28.3L5.0 27.3Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.2" d="M18.1 22.1L20.7 23.8L22.1 25.7L23.3 26.7" />
    <path class="ic-fill ic-fill--mint" opacity="0.91" d="M18.7 17.9L18.1 18.7L18.2 19.6L16.1 19.8L15.0 19.2L14.0 18.3L15.0 16.6L16.3 15.8Z" />
    <path class="ic-line ic-line--hair" style="--w:1.65" d="M6.2 22.3L23.6 22.6" />
  `,
  'bg-answer100': `
    <path class="ic-line ic-line--bold" style="--w:2.52" d="M8.0 4.8L15.8 14.3L24.1 24.7" />
    <path class="ic-line ic-line--bold" style="--w:2.84" d="M25.4 3.8L7.4 24.4" />
    <path class="ic-line" style="--w:2.16" d="M5.0 3.7L11.2 9.1L8.7 10.2L5.8 11.1" />
    <path class="ic-line" style="--w:2.19" d="M27.6 3.6L20.8 9.1L23.3 9.8L26.8 10.7" />
    <path class="ic-fill ic-fill--mustard" opacity="0.88" d="M17.4 15.7L17.2 16.9L17.1 18.2L14.4 18.5L13.7 17.9L12.8 17.0L13.0 15.7L12.7 14.6L14.1 14.0L15.0 13.7Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.53" d="M14.3 12.4L14.7 13.5L16.6 13.6L18.6 14.8" />
  `,
  'bg-answer500': `
    <path class="ic-fill ic-fill--cream" opacity="0.92" d="M5.1 7.0L15.2 6.4L16.3 7.2L17.0 7.8L14.9 19.1L5.2 18.5Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.23" d="M6.2 9.3L9.4 9.9L12.3 9.8L15.0 11.4L17.3 12.4" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.78" d="M7.2 10.1L9.3 11.6L11.6 12.6L14.9 12.7L17.6 13.3" />
    <path class="ic-line" style="--w:2.04" d="M4.9 9.9L11.5 8.2L16.2 8.3L16.2 9.7L17.0 10.1L16.2 19.0L6.5 20.7" />
    <path class="ic-line ic-ghost" style="--w:1.81" d="M5.3 8.7L16.0 8.5L16.4 13.1" />
    <path class="ic-fill ic-fill--mustard" opacity="0.86" d="M26.6 11.0L18.0 8.7L17.7 12.3L16.9 16.3L15.8 20.7L21.4 22.7L26.6 22.6Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.71" d="M18.9 7.8L23.9 12.0L27.8 17.0" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.64" d="M16.9 15.8L20.5 18.4L23.9 20.8" />
    <path class="ic-line" style="--w:2.21" d="M29.7 10.0L18.0 8.5L17.7 9.9L17.4 11.2L17.5 14.9L17.3 19.8L28.8 21.7" />
    <path class="ic-line ic-ghost" style="--w:1.81" d="M29.2 10.3L18.6 8.3L18.3 9.9L16.6 12.0" />
    <path class="ic-line ic-line--bold" style="--w:2.44" d="M4.7 24.7L10.4 22.7L13.6 24.8L17.4 24.0L19.1 25.1L20.6 25.0L24.2 24.0L30.0 26.5" />
  `,
  'bg-combo10': `
    <path class="ic-fill ic-fill--mustard" opacity="0.94" d="M11.7 2.5L7.5 10.3L8.8 10.4L11.1 10.5L9.9 14.2L9.4 18.4L12.4 14.1L16.0 8.9L14.3 8.2L12.5 8.4L13.3 2.7Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.67" d="M10.9 7.0L12.8 7.4L14.6 8.9" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.18" d="M9.6 9.1L13.4 11.1L16.1 13.0" />
    <path class="ic-line" style="--w:2.04" d="M14.1 1.9L8.9 12.1L11.4 12.5L13.5 12.3L11.2 19.1L17.4 10.5L15.5 10.1L13.9 9.8L14.1 7.4L14.3 2.0" />
    <path class="ic-line ic-ghost" style="--w:1.88" d="M13.7 1.7L9.2 12.3L15.2 12.0" />
    <path class="ic-fill ic-fill--ochre" opacity="0.94" d="M22.8 6.8L21.0 10.3L19.0 13.2L21.7 13.9L21.0 17.5L19.4 21.0L23.1 16.8L25.5 12.0L24.1 12.5L22.1 12.6L22.6 10.4L23.8 8.6Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.6" d="M22.8 17.5L24.7 16.3L26.6 15.1" />
    <path class="ic-line" style="--w:1.95" d="M25.3 7.0L20.4 15.2L21.8 15.2L23.3 15.1L22.0 22.1L26.4 14.6L25.8 14.7L24.9 13.8L25.7 12.2L25.4 7.4" />
    <path class="ic-line ic-ghost" style="--w:1.79" d="M25.1 7.2L20.1 15.3L21.8 15.3L25.2 14.0" />
  `,
  'bg-read10': `
    <path class="ic-fill ic-fill--cream" opacity="0.89" d="M4.9 9.4L25.1 9.7L24.6 16.2L24.8 23.9L15.6 22.8L7.4 24.1Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.56" d="M6.6 16.0L26.9 11.0" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.43" d="M6.5 18.2L27.0 12.8" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.43" d="M6.4 19.8L17.0 16.8L26.9 14.2" />
    <path class="ic-line" style="--w:2.31" d="M5.2 7.5L17.2 7.3L26.5 7.9L25.7 22.0L16.8 22.0L6.2 21.2" />
    <path class="ic-line ic-ghost" style="--w:1.55" d="M3.9 7.4L26.6 7.4L26.0 14.6L25.6 24.0" />
    <path class="ic-line ic-line--hair" style="--w:1.63" d="M16.4 8.3L17.1 14.6L17.3 21.3" />
    <path class="ic-line ic-line--bold" style="--w:2.6" d="M10.9 14.6L12.6 13.4L14.1 12.5L16.7 14.2L18.8 12.2L20.5 13.5L22.9 15.6" />
    <path class="ic-fill ic-fill--mint" opacity="0.95" d="M14.5 15.5L13.8 17.0L13.3 17.5L12.3 17.6L11.3 17.0L11.5 16.0L11.1 15.1L12.0 14.7L13.0 14.0Z" />
  `,
  'bg-readAll': `
    <path class="ic-fill ic-fill--mint" opacity="0.93" d="M6.5 18.7L25.6 17.6L26.0 20.2L7.2 21.7Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.6" d="M9.2 23.2L13.3 22.3L17.7 21.1L20.9 20.5L25.2 19.0" />
    <path class="ic-line" style="--w:1.98" d="M3.9 20.2L23.5 18.5L24.8 20.5L25.2 22.4L4.0 24.0" />
    <path class="ic-line ic-ghost" style="--w:1.87" d="M4.2 20.4L14.2 19.9L23.8 18.6L24.5 20.5L25.7 23.9" />
    <path class="ic-fill ic-fill--ochre" opacity="0.91" d="M5.0 14.2L13.6 13.4L22.1 13.2L22.0 15.6L14.4 16.3L6.7 17.0Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.35" d="M7.2 18.0L10.7 16.5L13.2 14.2" />
    <path class="ic-line" style="--w:2.24" d="M5.3 16.0L22.6 13.9L23.1 15.9L23.7 17.2L6.3 19.1" />
    <path class="ic-line ic-ghost" style="--w:1.86" d="M6.0 16.1L14.9 14.7L23.0 14.0L24.3 18.4" />
    <path class="ic-fill ic-fill--mustard" opacity="0.92" d="M10.6 11.1L16.6 10.4L23.5 9.6L24.1 11.5L25.1 13.9L18.6 14.4L11.9 14.6Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.81" d="M14.8 13.2L15.9 12.0L17.9 10.7L20.5 10.0L22.5 8.6" />
    <path class="ic-line" style="--w:2.36" d="M7.6 10.5L21.6 9.7L23.4 12.4L8.1 13.4" />
    <path class="ic-line ic-ghost" style="--w:1.75" d="M6.9 10.3L21.9 9.7L23.9 14.4" />
    <path class="ic-fill ic-fill--cream" opacity="0.91" d="M20.0 3.5L19.1 6.5L16.9 6.6L14.7 6.5L14.4 4.8L14.2 2.7L15.6 1.9L17.1 1.2Z" />
  `,
  'bg-review10': `
    <path class="ic-line ic-line--bold" style="--w:2.86" d="M9.9 9.4L7.3 14.1L6.7 17.0L8.1 19.6L10.0 22.8L12.8 24.0L17.9 24.5" />
    <path class="ic-line ic-line--bold" style="--w:2.49" d="M22.9 23.6L24.6 19.5L25.7 16.6L22.6 10.9L15.2 7.8" />
    <path class="ic-line" style="--w:2.2" d="M16.4 25.3L14.5 23.1L13.1 22.1L14.8 23.1L17.5 24.7" />
    <path class="ic-line" style="--w:2.33" d="M16.0 8.3L17.8 10.4L19.1 11.5L17.3 11.2L14.1 11.0" />
    <path class="ic-line ic-line--bold" style="--w:2.51" d="M10.3 16.5L14.6 19.8L17.3 16.3L21.7 12.2" />
  `,
  'bg-streak7': `
    <path class="ic-fill ic-fill--cream" opacity="0.94" d="M8.0 5.6L15.5 6.3L23.6 6.4L24.9 22.2L16.7 22.3L8.9 22.1Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.5" d="M6.9 16.8L9.2 15.1L11.7 13.1L16.6 9.3" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.6" d="M21.2 24.9L22.2 22.6L22.2 22.3L23.5 22.2" />
    <path class="ic-line" style="--w:2.11" d="M5.5 8.4L14.5 8.6L22.0 10.2L23.8 24.0L16.1 23.8L6.6 23.8" />
    <path class="ic-line ic-ghost" style="--w:1.86" d="M6.2 8.1L14.8 9.7L22.1 10.1L23.7 25.8" />
    <path class="ic-line ic-line--hair" style="--w:1.37" d="M7.7 12.7L22.4 13.4" />
    <path class="ic-fill ic-fill--mint" opacity="0.94" d="M15.3 16.1L15.1 16.9L15.0 17.5L14.2 17.4L13.2 17.3L12.8 16.4L12.5 15.8L13.5 15.1L14.2 14.5Z" />
    <path class="ic-fill ic-fill--mint" opacity="0.89" d="M21.6 18.8L21.3 19.5L21.0 20.5L19.0 20.0L18.9 19.2L18.5 18.4L20.2 17.3Z" />
    <path class="ic-fill ic-fill--ochre" opacity="0.88" d="M17.0 4.1L20.4 9.4L19.9 9.9L19.3 10.9L20.2 13.2L21.8 13.7L19.9 17.6L17.6 16.3L14.4 14.5L15.2 12.2L16.3 9.2Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.27" d="M13.1 11.3L18.7 15.6" />
    <path class="ic-line" style="--w:1.9" d="M15.3 2.6L18.9 8.1L17.4 10.4L20.4 13.0L19.4 14.6L17.4 15.6L13.5 12.9L15.9 6.5" />
    <path class="ic-line ic-ghost" style="--w:1.71" d="M15.7 2.3L17.9 5.2L19.1 7.7L17.2 11.4" />
  `,
  'bg-days30': `
    <path class="ic-fill ic-fill--cream" opacity="0.92" d="M5.6 5.3L26.9 5.6L28.8 25.2L8.2 25.1Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.63" d="M5.5 24.0L10.6 20.4L14.6 15.5L19.4 11.3L23.7 6.4" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.59" d="M8.5 27.0L12.9 22.8L17.3 19.4L21.3 15.6L25.9 11.5" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.53" d="M24.3 27.2L25.3 26.5L25.9 26.3L26.6 25.3" />
    <path class="ic-line" style="--w:2.34" d="M3.3 7.5L15.8 7.3L26.5 7.8L26.8 18.2L27.7 28.2L17.1 27.8L4.4 26.9" />
    <path class="ic-line ic-ghost" style="--w:1.54" d="M2.5 7.7L26.3 7.7L26.1 17.6L28.0 30.6" />
    <path class="ic-line ic-line--bold" style="--w:2.43" d="M4.1 13.5L15.3 13.0L26.6 13.2" />
    <path class="ic-line" style="--w:2.32" d="M10.4 4.1L12.1 11.5" />
    <path class="ic-line" style="--w:2.33" d="M21.2 4.4L20.6 8.3L20.5 13.4" />
    <path class="ic-fill ic-fill--mint" opacity="0.91" d="M11.3 18.1L11.0 19.9L9.2 19.3L8.7 17.4L9.1 17.1L10.0 17.0Z" />
    <path class="ic-fill ic-fill--mint" opacity="0.88" d="M19.7 19.0L19.5 19.9L19.3 20.8L18.4 20.6L17.5 20.4L17.2 19.8L17.0 18.8L18.8 17.9Z" />
    <path class="ic-fill ic-fill--mint" opacity="0.9" d="M12.0 23.5L11.6 24.8L9.7 25.0L8.7 23.5L9.9 22.9L10.5 22.5Z" />
    <path class="ic-fill ic-fill--mint" opacity="0.87" d="M22.2 23.8L21.9 24.5L21.5 25.1L20.5 25.2L19.6 25.1L19.0 24.4L18.6 23.5L19.6 22.8L20.4 22.6Z" />
  `,
  'bg-heroesAll': `
    <path class="ic-fill ic-fill--mint" opacity="0.9" d="M9.4 13.7L11.1 14.9L12.9 15.4L13.0 22.8L11.3 24.9L8.8 26.8L6.7 24.8L5.0 22.6L5.7 19.4L5.4 16.2Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.73" d="M6.0 22.2L8.6 20.6L10.6 19.8L12.9 18.3L15.2 17.1" />
    <path class="ic-line" style="--w:1.97" d="M9.1 12.1L13.8 13.4L14.3 17.0L14.4 20.3L10.8 24.6L8.7 22.6L6.5 20.5L6.4 17.5L6.8 13.6" />
    <path class="ic-line ic-ghost" style="--w:1.87" d="M9.1 11.8L13.9 13.8L14.2 17.1L14.4 22.3" />
    <path class="ic-fill ic-fill--ochre" opacity="0.89" d="M21.4 9.9L24.0 10.5L25.7 10.8L26.3 18.2L22.2 23.0L18.7 18.1L18.6 12.5Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.79" d="M18.8 15.4L19.8 13.7L21.9 12.9L23.4 12.0L25.9 11.3" />
    <path class="ic-line" style="--w:2.01" d="M22.4 9.6L26.7 13.9L27.3 16.4L27.4 19.4L25.9 22.0L23.7 24.6L19.9 20.8L19.4 17.3L18.9 12.6" />
    <path class="ic-line ic-ghost" style="--w:1.81" d="M22.0 9.8L27.0 13.7L27.1 20.5" />
    <path class="ic-fill ic-fill--mustard" opacity="0.89" d="M15.7 7.4L18.2 7.8L19.7 9.4L20.0 17.6L18.0 21.1L15.8 23.9L12.4 20.7L10.3 18.2L10.2 13.5L10.6 9.8Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.29" d="M11.3 9.2L13.5 11.3L17.2 13.0L19.5 14.9L22.7 17.1" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.5" d="M11.2 13.6L14.1 14.3L15.9 15.7L18.0 18.6L19.6 20.0" />
    <path class="ic-line" style="--w:2.02" d="M15.5 5.1L21.2 8.0L21.5 12.3L21.4 16.0L18.9 19.2L16.4 22.7L14.1 20.2L11.4 17.1L11.7 13.1L11.1 6.4" />
    <path class="ic-line ic-ghost" style="--w:1.92" d="M16.2 5.3L21.2 8.4L21.2 18.3" />
    <path class="ic-line ic-line--bold" style="--w:2.68" d="M16.5 9.1L17.2 20.2" />
  `,
  'bg-slang': `
    <path class="ic-fill ic-fill--mint" opacity="0.95" d="M2.5 9.6L3.3 6.7L3.9 5.2L6.7 3.7L10.3 3.2L17.3 4.7L21.7 8.8L20.8 10.5L20.3 13.3L18.0 16.2L14.4 17.8L6.8 16.7L4.6 17.7L2.4 19.1Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.7" d="M3.9 10.5L11.6 13.9L19.5 16.8" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.36" d="M3.6 15.5L5.6 15.6L6.9 16.3L8.4 17.0L8.8 17.8" />
    <path class="ic-line" style="--w:2.12" d="M4.4 11.7L5.4 6.8L11.5 3.7L19.3 5.8L20.7 7.8L22.2 9.4L21.9 14.7L19.0 16.0L17.0 18.7L8.8 17.3L7.2 19.0L2.6 20.7" />
    <path class="ic-line ic-ghost" style="--w:1.57" d="M3.6 12.1L5.1 8.6L5.4 6.7L8.5 5.3L11.4 3.8L15.6 4.6L21.1 5.7" />
    <path class="ic-line ic-line--bold" style="--w:2.52" d="M11.4 7.4L9.7 13.9" />
    <path class="ic-line ic-line--bold" style="--w:2.47" d="M16.4 7.5L14.6 14.4" />
    <path class="ic-fill ic-fill--mustard" opacity="0.88" d="M28.5 20.1L27.4 23.4L26.3 23.5L25.0 23.6L22.6 21.8L23.3 19.5L26.2 18.3Z" />
  `,
  'bg-perfect': `
    <path class="ic-fill ic-fill--mint" opacity="0.94" d="M14.2 1.9L24.0 5.9L24.3 6.0L23.1 19.4L17.9 22.7L13.6 26.8L4.0 17.8L3.6 12.2L3.7 5.5L4.2 4.9L5.8 4.8Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.85" d="M4.9 13.1L7.6 10.8L10.7 7.9L13.9 6.0L16.4 3.6" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.38" d="M7.8 21.8L16.4 14.2L24.9 6.2" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.26" d="M13.5 27.7L19.1 22.1L22.4 20.1L25.1 17.3" />
    <path class="ic-line" style="--w:2.04" d="M15.0 2.2L24.4 6.1L25.2 7.1L26.4 7.3L23.8 20.3L19.2 24.1L14.3 28.2L4.4 18.6L4.1 7.2L5.6 6.0L9.2 5.0" />
    <path class="ic-line ic-ghost" style="--w:1.8" d="M13.3 1.5L20.7 3.8L24.8 6.1L28.7 9.6" />
    <path class="ic-line ic-line--bold" style="--w:2.43" d="M8.7 12.9L10.4 16.9L12.7 18.9L17.2 14.5L23.3 9.1" />
  `,
  'bg-combo20': `
    <path class="ic-fill ic-fill--ochre" opacity="0.88" d="M10.5 10.6L8.4 13.1L6.9 15.9L7.9 16.3L9.9 16.1L7.2 22.0L12.6 15.2L9.8 14.9Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.48" d="M7.8 15.5L8.2 14.3L9.3 14.5L12.2 14.1" />
    <path class="ic-line" style="--w:1.97" d="M9.4 7.9L8.0 11.8L6.4 14.5L9.0 14.6L7.8 17.3L6.6 20.4L9.6 17.5L12.1 14.0L8.3 14.0" />
    <path class="ic-line ic-ghost" style="--w:1.8" d="M9.8 7.7L7.6 11.7L6.4 14.9L7.4 14.3L11.3 15.0" />
    <path class="ic-fill ic-fill--mustard" opacity="0.91" d="M18.2 6.0L16.7 10.4L15.1 14.3L16.3 14.4L17.8 14.8L16.0 18.6L15.7 23.2L19.1 18.5L21.7 13.1L20.3 13.0L19.5 13.0Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.74" d="M13.0 11.2L14.8 11.8L15.0 12.7L15.4 13.0L17.0 13.5" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.23" d="M16.0 13.1L16.7 13.2L17.3 13.2L18.3 13.9L19.5 14.8" />
    <path class="ic-line" style="--w:2.19" d="M17.6 4.0L15.4 8.9L13.6 12.5L14.7 13.3L16.0 13.2L14.6 21.8L17.1 16.9L20.4 12.6L18.9 12.3L15.5 12.7" />
    <path class="ic-line ic-ghost" style="--w:1.77" d="M18.2 3.6L13.5 12.6L17.6 14.2" />
    <path class="ic-fill ic-fill--ochre" opacity="0.93" d="M24.3 9.8L22.6 12.6L20.8 15.9L23.2 16.5L22.8 19.6L21.7 22.0L26.3 15.0L24.0 15.0Z" />
    <path class="ic-line" style="--w:2.11" d="M25.5 8.5L21.5 15.1L24.5 14.7L22.3 20.4L27.6 14.2L26.8 14.1L24.5 13.4" />
    <path class="ic-line ic-ghost" style="--w:1.64" d="M25.3 7.3L21.7 15.5L26.9 14.8" />
  `,
  'bg-correct500': `
    <path class="ic-fill ic-fill--cream" opacity="0.9" d="M16.7 2.8L17.4 6.0L18.1 9.9L17.6 20.1L14.4 19.3L13.9 9.0Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.58" d="M12.6 11.3L13.7 11.3L15.3 12.8L17.8 14.7" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.48" d="M12.0 16.2L13.8 16.5L14.6 16.9L15.4 17.0L15.7 18.1" />
    <path class="ic-line" style="--w:2.24" d="M13.5 0.7L18.0 7.3L17.8 12.0L16.8 17.0L15.4 17.7L13.5 17.2L10.9 6.0" />
    <path class="ic-line ic-ghost" style="--w:1.8" d="M13.0 0.2L17.7 7.3L17.7 11.9L17.2 19.3" />
    <path class="ic-fill ic-fill--mint" opacity="0.86" d="M5.9 16.2L20.3 16.5L20.0 19.6L14.1 19.5L7.4 19.8Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.27" d="M18.1 17.4L20.2 18.4L23.0 18.9" />
    <path class="ic-line" style="--w:2.31" d="M6.8 17.4L22.4 17.7L22.6 19.7L22.4 21.0L5.8 19.9" />
    <path class="ic-line ic-ghost" style="--w:1.57" d="M7.3 16.9L22.4 18.0L22.5 22.5" />
    <path class="ic-fill ic-fill--ochre" opacity="0.93" d="M14.7 18.9L17.5 19.7L18.4 25.8L15.0 24.8Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.34" d="M13.6 24.7L14.9 24.5L15.1 25.4L16.0 24.5L17.5 24.5" />
    <path class="ic-line" style="--w:2.13" d="M12.5 20.7L17.0 21.7L17.0 23.8L16.7 27.1L15.3 26.6L12.4 25.1" />
    <path class="ic-line ic-ghost" style="--w:1.61" d="M11.4 20.2L15.3 21.3L17.0 21.4L17.1 24.2L17.3 28.8" />
    <path class="ic-fill ic-fill--mustard" opacity="0.92" d="M5.6 5.4L5.0 6.5L4.7 7.9L3.5 7.9L2.7 7.9L1.5 5.3L3.7 3.9Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.87" d="M27.8 6.1L27.4 7.0L27.4 8.4L26.3 8.4L25.0 8.2L24.7 7.6L24.2 6.3L25.0 5.6L26.0 4.9Z" />
  `,
  'bg-read20': `
    <path class="ic-fill ic-fill--cream" opacity="0.91" d="M5.6 9.9L22.6 9.5L21.5 26.0L4.5 24.3Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.71" d="M18.4 9.3L21.1 9.7L24.2 10.4" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.82" d="M7.1 9.2L15.6 13.5L24.4 16.7" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.19" d="M5.7 16.7L10.6 18.7L14.2 20.8L19.4 23.1L23.7 24.0" />
    <path class="ic-line" style="--w:2.09" d="M5.9 8.6L14.7 8.5L23.2 9.0L23.7 16.5L23.5 24.3L14.7 24.0L3.9 23.6" />
    <path class="ic-line ic-ghost" style="--w:1.63" d="M3.6 7.4L22.9 8.3L23.6 26.4" />
    <path class="ic-line ic-line--hair" style="--w:1.67" d="M10.1 11.7L15.5 12.6" />
    <path class="ic-line ic-line--hair" style="--w:1.33" d="M9.6 15.6L13.9 16.2" />
    <path class="ic-fill ic-fill--ochre" opacity="0.87" d="M18.2 4.7L20.5 5.1L22.4 5.0L20.4 15.5L19.1 13.4L17.6 15.3Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.31" d="M16.2 8.6L19.2 8.0L21.2 6.7" />
    <path class="ic-line" style="--w:2.09" d="M15.1 6.6L21.4 6.6L19.7 18.1L19.4 16.4L18.3 14.8L17.3 15.6L16.6 18.7" />
    <path class="ic-line ic-ghost" style="--w:1.55" d="M16.2 5.6L19.5 7.0L21.5 6.7L20.5 12.5L20.0 20.0" />
    <path class="ic-fill ic-fill--mustard" opacity="0.88" d="M9.1 3.1L8.3 5.0L7.0 4.6L5.5 4.7L4.9 2.7L7.3 1.2Z" />
  `,
  'bg-review50': `
    <path class="ic-fill ic-fill--mint" opacity="0.95" d="M16.6 12.1L15.7 17.3L14.1 19.0L11.5 21.2L7.2 17.7L4.2 13.8L5.3 11.5L7.4 10.1L10.3 8.8L12.2 9.4Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.6" d="M8.2 9.3L12.6 11.2L17.8 12.8" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.62" d="M6.5 14.4L8.3 15.2L10.6 15.6L12.8 17.0L15.4 18.1" />
    <path class="ic-line" style="--w:2.07" d="M17.0 8.7L17.2 14.4L16.1 17.1L13.2 20.3L11.0 17.8L9.0 16.2L7.4 15.0L5.1 12.6L9.1 8.5L10.9 8.6L16.2 8.5" />
    <path class="ic-line ic-ghost" style="--w:1.84" d="M18.0 9.5L17.1 14.1L16.4 16.6L14.7 18.0L11.8 21.5" />
    <path class="ic-line ic-line--bold" style="--w:2.32" d="M16.2 18.0L20.4 21.1L25.3 25.6" />
    <path class="ic-line" style="--w:2.09" d="M8.2 10.3L12.0 13.5L15.1 16.6" />
    <path class="ic-line" style="--w:2.04" d="M15.3 8.8L8.7 17.5" />
    <path class="ic-line ic-line--bold" style="--w:2.32" d="M18.8 21.4L21.6 23.2L22.6 24.6L25.0 21.6L27.9 17.8" />
  `,
  'bg-streak14': `
    <path class="ic-fill ic-fill--ochre" opacity="0.89" d="M10.8 4.2L12.6 7.1L13.9 9.2L13.7 11.3L13.1 12.7L14.8 14.1L16.1 16.4L11.6 21.1L8.6 20.0L5.6 17.5L8.1 11.6Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.56" d="M7.3 17.0L9.2 15.0L11.8 12.3L14.5 10.3L16.3 7.8" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.67" d="M9.7 18.8L13.1 15.9L14.9 13.8L17.1 12.2" />
    <path class="ic-line" style="--w:2.29" d="M10.7 1.2L16.4 8.7L15.5 10.1L14.4 10.5L15.8 12.2L18.0 13.5L15.3 17.0L12.5 19.5L7.0 15.3L10.6 8.6" />
    <path class="ic-line ic-ghost" style="--w:1.92" d="M9.9 -0.6L13.8 5.8L16.5 9.2L15.5 9.9L12.8 12.1" />
    <path class="ic-fill ic-fill--mustard" opacity="0.87" d="M24.7 9.5L26.8 15.7L24.9 17.0L27.0 20.0L24.4 21.6L21.8 23.6L21.2 21.4L19.5 19.6L20.9 14.9Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.81" d="M20.1 13.0L22.2 14.3L24.5 15.7" />
    <path class="ic-line" style="--w:2.06" d="M21.6 8.0L24.0 11.2L25.8 13.9L24.1 15.2L26.2 18.7L23.9 20.7L21.8 22.4L20.1 20.2L18.5 18.4L19.2 15.9L19.9 13.0" />
    <path class="ic-line ic-ghost" style="--w:1.67" d="M21.3 7.0L25.5 14.0L23.2 16.4" />
    <path class="ic-fill ic-fill--mint" opacity="0.94" d="M30.2 4.0L29.6 5.1L29.3 6.4L26.4 6.5L26.5 5.5L26.3 4.3L28.4 2.7Z" />
  `,
  'bg-dailySlam': `
    <path class="ic-fill ic-fill--mustard" opacity="0.91" d="M8.1 5.2L8.9 7.4L8.4 11.3L11.1 16.8L18.5 16.0L21.5 11.2L19.9 3.8Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.72" d="M9.1 7.4L12.5 8.3L15.2 10.2L19.1 11.8L22.8 14.1" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.57" d="M8.8 12.1L11.6 13.3L13.8 15.3L16.6 16.8L18.9 17.5" />
    <path class="ic-line" style="--w:2.17" d="M9.2 4.5L9.5 10.4L10.1 13.4L13.1 18.1L17.0 17.4L20.1 16.3L22.2 14.4L22.7 12.6L22.8 2.9" />
    <path class="ic-line ic-ghost" style="--w:1.9" d="M9.1 4.6L9.0 9.9L9.6 13.3L15.3 20.8" />
    <path class="ic-line" style="--w:2.05" d="M12.0 7.0L5.6 9.5L6.9 13.4L9.1 13.1L11.8 13.6" />
    <path class="ic-line" style="--w:1.94" d="M20.1 7.0L26.5 7.7L26.3 10.1L25.4 12.9L23.8 13.5L21.1 12.4" />
    <path class="ic-line ic-line--bold" style="--w:2.78" d="M16.9 15.9L16.8 19.0L17.2 21.5" />
    <path class="ic-fill ic-fill--ochre" opacity="0.95" d="M15.6 18.6L21.9 18.3L24.2 19.7L24.9 22.5L19.1 22.9L13.4 22.4Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.61" d="M17.8 20.0L22.6 24.2" />
    <path class="ic-fill ic-fill--cream" opacity="0.87" d="M13.4 3.2L12.6 4.8L11.8 5.4L11.2 5.1L10.1 3.6L11.8 2.3Z" />
    <path class="ic-fill ic-fill--cream" opacity="0.92" d="M18.2 5.2L18.0 6.5L18.4 7.3L16.0 7.6L15.5 5.2L16.2 4.9L16.9 4.4Z" />
    <path class="ic-fill ic-fill--cream" opacity="0.87" d="M23.1 4.6L23.1 5.6L22.9 6.6L21.6 6.7L20.3 6.4L19.9 5.1L20.6 4.1L21.1 3.6Z" />
  `,
  'bg-challenge': `
    <path class="ic-fill ic-fill--cream" opacity="0.87" d="M5.2 15.0L15.8 13.6L25.3 11.8L28.6 25.0L17.1 27.4L6.9 28.2Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.65" d="M21.2 10.9L22.5 11.8L23.6 11.7L24.5 13.5" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.45" d="M9.5 11.3L17.0 18.7L21.4 21.6L24.6 24.7" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.55" d="M7.4 12.5L11.3 15.6L14.7 19.1L21.9 24.6" />
    <path class="ic-line" style="--w:2.0" d="M1.4 13.8L13.9 12.0L23.1 10.7L25.0 17.3L25.5 24.7L3.7 26.7" />
    <path class="ic-line ic-ghost" style="--w:1.89" d="M2.0 13.3L23.2 10.2L25.3 27.4" />
    <path class="ic-line ic-line--bold" style="--w:2.48" d="M15.1 3.9L16.8 10.1L17.5 16.5" />
    <path class="ic-fill ic-fill--mint" opacity="0.88" d="M15.9 3.9L25.7 4.4L24.5 7.1L22.7 9.8L24.4 11.0L25.6 11.6L21.3 11.3L17.0 10.1Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.57" d="M19.7 5.7L20.7 5.1L22.3 6.7L22.9 6.7L24.4 7.8" />
    <path class="ic-line" style="--w:2.15" d="M13.4 4.8L24.6 6.3L23.0 7.9L20.9 10.4L22.6 11.6L23.9 13.2L14.2 11.3" />
    <path class="ic-line ic-ghost" style="--w:1.69" d="M13.3 5.1L20.0 5.6L24.8 6.1L22.8 7.8L19.7 12.3" />
  `,
  'bg-vocab': `
    <path class="ic-fill ic-fill--cream" opacity="0.88" d="M5.5 6.1L14.0 5.4L21.3 5.3L23.4 21.7L16.1 22.5L8.4 22.4Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.6" d="M17.2 6.5L21.2 8.7L24.1 11.2" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.84" d="M15.9 6.9L18.5 8.3L20.7 10.0L24.1 13.6" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.15" d="M7.0 9.2L11.0 12.8L14.8 15.8L19.2 19.4L23.3 23.3" />
    <path class="ic-line" style="--w:2.38" d="M3.4 8.3L21.9 7.3L25.0 22.1L7.1 23.2" />
    <path class="ic-line ic-ghost" style="--w:1.83" d="M4.7 8.7L14.0 7.8L21.7 7.3L26.1 25.2" />
    <path class="ic-line ic-line--bold" style="--w:2.82" d="M10.5 20.6L13.4 14.3L15.2 8.9L21.4 20.8" />
    <path class="ic-line ic-line--bold" style="--w:2.41" d="M11.7 16.1L20.3 15.5" />
    <path class="ic-fill ic-fill--mustard" opacity="0.88" d="M25.4 1.9L24.9 2.6L24.2 4.2L22.8 4.1L21.5 4.5L20.4 1.8L23.3 -0.4Z" />
  `,
  'bg-streak30': `
    <path class="ic-fill ic-fill--ochre" opacity="0.95" d="M11.9 3.9L17.1 9.0L16.6 12.1L20.0 14.8L21.4 21.7L6.3 23.1L6.4 19.8L6.6 15.3L8.5 12.1L8.1 10.1L7.9 7.3Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.69" d="M7.9 11.5L12.2 12.1L15.4 13.8L19.2 15.6L22.8 16.3" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.69" d="M7.6 15.4L21.1 20.1" />
    <path class="ic-line" style="--w:2.38" d="M13.1 1.1L18.5 8.0L18.4 10.9L19.4 11.9L20.9 13.9L22.2 20.6L14.3 20.7L6.4 21.3L7.5 17.0L8.4 12.9L9.6 10.2L11.1 3.8" />
    <path class="ic-line ic-ghost" style="--w:1.52" d="M12.7 0.4L16.4 4.6L18.5 7.4L17.8 13.4" />
    <path class="ic-fill ic-fill--mustard" opacity="0.88" d="M13.3 9.9L16.6 14.2L15.9 19.0L13.6 18.6L11.3 18.4L10.9 16.1L10.2 14.0Z" />
    <path class="ic-hatch ic-hatch--ochre" style="--w:1.39" d="M12.1 15.4L14.5 13.8L16.5 12.9" />
    <path class="ic-line" style="--w:2.33" d="M13.6 9.8L18.0 16.1L16.4 19.5L14.1 20.4L12.6 19.9L11.7 17.9L11.3 14.8" />
    <path class="ic-line ic-ghost" style="--w:1.58" d="M13.6 9.3L17.8 16.1L15.7 20.8" />
    <path class="ic-fill ic-fill--cream" opacity="0.9" d="M5.7 22.3L16.3 21.4L26.8 20.7L26.9 24.9L6.0 27.8Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.64" d="M4.7 24.9L5.3 24.1L6.7 24.3L8.3 23.3L9.0 22.5" />
    <path class="ic-line" style="--w:2.36" d="M3.4 23.4L14.7 21.8L25.5 20.9L25.3 23.8L25.3 26.5L15.9 27.4L4.4 28.2" />
    <path class="ic-line ic-ghost" style="--w:1.75" d="M3.5 23.2L14.9 22.1L25.4 21.3L25.4 23.5L25.2 27.8" />
    <path class="ic-fill ic-fill--mint" opacity="0.9" d="M24.4 3.3L23.9 5.5L22.6 5.7L21.4 5.7L21.2 4.9L20.9 3.5L22.0 2.8Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.92" d="M4.6 8.0L3.6 9.9L2.9 10.0L1.9 10.0L1.3 8.4L2.9 7.3Z" />
  `,
  'bg-perfectWeek': `
    <path class="ic-fill ic-fill--cream" opacity="0.9" d="M4.0 5.5L15.0 5.4L25.5 6.6L26.1 25.5L15.9 24.6L5.8 24.9Z" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.43" d="M17.4 7.2L22.9 11.2L28.1 14.8" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.89" d="M6.9 6.4L18.0 14.7L22.8 19.7L28.8 23.3" />
    <path class="ic-hatch ic-hatch--mustard" style="--w:1.37" d="M4.9 15.3L9.2 18.4L12.5 20.9L15.9 24.1L20.0 27.1" />
    <path class="ic-line" style="--w:2.08" d="M3.9 7.2L16.7 6.5L27.0 6.3L27.0 16.9L28.1 26.5L17.4 25.5L3.6 25.5" />
    <path class="ic-line ic-ghost" style="--w:1.55" d="M3.6 7.1L27.3 6.8L27.6 16.6L28.7 29.1" />
    <path class="ic-line ic-line--bold" style="--w:2.37" d="M4.4 13.3L16.6 13.3L28.3 13.3" />
    <path class="ic-fill ic-fill--mustard" opacity="0.92" d="M11.9 18.2L11.2 20.9L9.8 20.7L8.7 20.5L8.2 19.2L7.8 18.4L9.7 16.7Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.91" d="M16.8 18.5L16.0 20.3L15.0 20.5L13.5 20.5L12.9 19.2L12.6 17.7L13.7 16.9L14.7 16.7Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.92" d="M25.3 17.1L24.9 17.9L24.5 19.2L22.1 19.2L20.7 16.8L22.2 16.2L23.1 15.4Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.92" d="M15.7 20.7L14.7 22.7L13.6 22.6L12.3 22.8L11.7 21.7L11.6 19.9L13.6 19.2Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.9" d="M20.8 23.1L20.6 24.2L20.2 25.2L17.7 25.1L16.8 22.6L17.9 21.5L18.9 20.7Z" />
  `,
  'bg-constAll': `
    <path class="ic-fill ic-fill--mint" opacity="0.93" d="M26.9 16.0L26.1 20.9L22.9 24.7L18.4 27.6L15.8 27.4L12.1 27.0L10.1 25.3L9.1 23.7L5.8 19.3L6.8 13.9L9.9 9.0L12.5 8.1L15.1 7.1L18.7 7.1L21.4 7.6L24.8 9.9Z" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.51" d="M6.3 9.8L16.2 12.3L26.8 15.2" />
    <path class="ic-hatch ic-hatch--mint" style="--w:1.72" d="M5.1 20.0L8.4 21.5L12.9 22.5L17.2 22.7L20.9 24.4" />
    <path class="ic-line" style="--w:2.24" d="M25.6 12.9L25.2 16.1L24.4 18.6L22.7 20.7L21.8 23.1L19.4 24.3L16.3 25.4L13.8 25.6L10.7 25.7L8.7 24.0L6.6 22.3L6.0 20.0L5.2 17.6L5.6 15.0L5.7 12.6L7.2 9.5L8.6 7.0L11.9 6.5L14.2 4.4L16.6 4.2L19.3 5.4L21.3 6.7L25.1 10.0" />
    <path class="ic-line ic-ghost" style="--w:1.83" d="M26.2 11.7L24.3 18.3L22.8 20.7L21.5 23.3L16.7 26.0L13.1 25.5L9.3 24.6" />
    <path class="ic-fill ic-fill--mustard" opacity="0.9" d="M18.5 4.1L18.5 4.9L18.9 5.5L19.7 5.6L20.2 5.4L19.4 5.9L18.5 6.6L18.8 7.5L18.7 8.1L17.9 7.6L17.2 7.9L16.6 8.4L16.8 7.4L17.3 7.0L16.7 6.2L15.7 5.7L17.7 5.7Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.87" d="M25.6 8.0L25.9 8.7L25.9 9.6L26.4 9.7L27.0 10.0L26.3 10.5L26.0 11.3L26.2 12.0L25.7 11.2L24.9 10.8L24.3 11.4L23.7 11.8L23.9 10.8L22.7 9.4L24.4 9.2Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.95" d="M24.8 15.2L25.1 16.8L26.9 16.4L25.6 18.0L25.6 19.2L24.3 18.6L24.0 18.7L23.1 19.1L23.5 18.4L24.1 17.6L22.9 16.7L23.4 16.6L24.1 16.3Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.92" d="M20.5 19.2L21.1 20.7L21.7 20.6L22.3 20.8L21.2 21.9L21.4 22.3L21.3 22.9L20.3 22.3L19.8 22.5L18.8 22.8L19.3 21.3L19.1 20.7L18.9 20.6L19.6 20.3L20.1 20.6Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.86" d="M12.4 22.4L13.2 23.7L14.4 23.7L14.1 24.3L13.3 24.4L13.6 26.0L12.5 25.4L10.9 25.7L11.4 24.4L11.3 23.9L10.8 23.7L12.0 23.2Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.95" d="M5.7 18.2L6.1 20.1L6.6 20.2L7.7 19.9L6.1 21.0L6.3 21.9L6.4 23.0L5.5 22.2L5.5 21.5L4.4 22.0L3.8 22.4L4.2 21.9L4.6 21.1L3.2 20.1L3.8 20.0L4.8 19.8Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.89" d="M6.6 10.6L6.4 12.1L7.3 12.2L7.9 12.5L7.3 13.4L7.1 14.8L5.7 14.0L4.9 14.1L4.2 14.5L4.5 13.9L4.9 13.1L5.3 12.0Z" />
    <path class="ic-fill ic-fill--mustard" opacity="0.89" d="M8.2 6.4L8.7 8.0L10.1 8.4L8.8 8.8L8.5 10.0L8.8 10.8L8.3 10.3L7.6 9.4L7.2 10.3L6.8 10.3L6.8 10.0L7.0 9.4L6.1 8.2L7.5 7.9Z" />
    <path class="ic-fill ic-fill--ochre" opacity="0.88" d="M14.1 10.8L14.8 13.5L17.2 13.2L16.4 14.1L14.7 14.7L15.6 17.2L14.7 16.8L13.5 15.6L12.4 16.4L11.0 16.8L11.4 15.4L12.0 14.4L11.1 13.1L10.2 12.7L11.5 13.0L12.6 12.3Z" />
  `
};

/**
 * 生成内联 SVG。
 * @param name 图标名
 * @param size 显示边长（px），默认 24；网格固定 32，靠 viewBox 缩放
 * @param extraClass 追加到 <svg> 上的类名，用于局部状态配色
 */
export function icon(name: IconName, size = 24, extraClass = ''): string {
  const body = PATHS[name] ?? '';
  return `<svg class="ic${extraClass ? ` ${extraClass}` : ''}" viewBox="0 0 32 32" width="${size}" height="${size}" aria-hidden="true" focusable="false">${body}</svg>`;
}
