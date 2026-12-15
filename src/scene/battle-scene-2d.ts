import type { Monster, Role, MonsterShape } from '../core/data';
import { cssColor } from '../core/data';
import { characterBBox, heroImageName, loadCharacterImage, monsterImageName } from './character-images';

export type Side = 'hero' | 'monster';

type AnimKind = 'idle' | 'attack' | 'hit';

interface Anim {
  kind: AnimKind;
  start: number;
}

/** 角色表情状态：不同的战斗场景下的面部表情 */
type Expression = 'neutral' | 'happy' | 'attack' | 'surprised' | 'sad' | 'excited' | 'determined' | 'angry' | 'dizzy';

/** 表情状态机：from → to 之间在 EXPRESSION_TRANSITION_MS 内平滑切换。 */
interface ExpressionState {
  from: Expression;
  to: Expression;
  /** 切换起始时间戳（performance.now()） */
  start: number;
}

/** 一次命中的特效记录：冲击环 + 蜡笔碎屑 + 集中线 + 伤害数字。 */
interface Impact {
  /** 被击中的一方 */
  side: Side;
  start: number;
  crit: boolean;
  damage: number;
  /** 固定种子的随机数，保证同一击的碎屑形状稳定（不逐帧抖动） */
  seed: number;
}

/** 打击特效时长：普通 520ms，暴击 760ms。 */
const IMPACT_MS = 520;
const CRIT_IMPACT_MS = 760;
/** 同时保有的特效上限，防止快速连点堆积拖慢渲染。 */
const MAX_IMPACTS = 6;
const CRAYON_INK = '#4f4c2e';

/** 胜利庆祝时长：怪物消散 + 纸屑。 */
const CELEBRATE_MS = 2200;

/** 胜利庆祝：怪物淡出旋转缩小，纸屑从上飘落。 */
interface Celebration {
  start: number;
  seed: number;
}

/** 表情过渡时间常量 */
const EXPRESSION_TRANSITION_MS = 150; // 表情切换动画时长

/** 一次性表情：显示一段时间后自动回落到 determined（勇士）或 neutral（怪物）。 */
const TRANSIENT_EXPRESSIONS: ReadonlySet<Expression> = new Set<Expression>(['attack', 'surprised', 'dizzy']);
/** 一次性表情的停留时长（毫秒） */
const TRANSIENT_HOLD_MS = 900;

/** 攻击强度：普通攻击与暴击在表情、震屏、弧线上都不同。 */
type AttackPower = 'normal' | 'crit';

/**
 * 面部表情参数集：所有表情都折算成一组可插值的数值，
 * 表情切换动画 = 两组参数随过渡进度线性混合，实现平滑形变而非硬切。
 */
interface FaceParams {
  /** 整体眼睛大小倍率 */
  eyeScale: number;
  /** 睁眼程度：<1 眯眼笑，1 正常，>1 瞪大 */
  eyeOpen: number;
  /** 瞳孔朝对手方向偏移量（像素） */
  pupilShift: number;
  /** 眼睑/怒目倾斜（正值 = 生气的斜眼） */
  browAngle: number;
  /** 嘴角弧度：-1 大哭，0 平，1 大笑 */
  mouthCurve: number;
  /** 张嘴程度 0-1 */
  mouthOpen: number;
  /** 眼中高光强度 0-1 */
  glow: number;
  /** 愤怒红瞳强度 0-1 */
  redness: number;
  /** 晕眩（蚊香眼）强度 0-1 */
  dizzy: number;
  /** 汗滴强度 0-1 */
  sweat: number;
}

/** 每种表情的基准参数。 */
const FACE_TABLE: Record<Expression, FaceParams> = {
  neutral:    { eyeScale: 1.00, eyeOpen: 1.00, pupilShift: 0.0, browAngle:  0.00, mouthCurve:  0.30, mouthOpen: 0.10, glow: 0.20, redness: 0.0, dizzy: 0, sweat: 0 },
  happy:      { eyeScale: 1.05, eyeOpen: 0.55, pupilShift: 0.0, browAngle: -0.10, mouthCurve:  1.00, mouthOpen: 0.50, glow: 0.50, redness: 0.1, dizzy: 0, sweat: 0 },
  excited:    { eyeScale: 1.15, eyeOpen: 1.10, pupilShift: 0.5, browAngle: -0.15, mouthCurve:  1.00, mouthOpen: 0.80, glow: 0.90, redness: 0.1, dizzy: 0, sweat: 0 },
  determined: { eyeScale: 1.05, eyeOpen: 0.85, pupilShift: 1.5, browAngle:  0.20, mouthCurve: -0.20, mouthOpen: 0.10, glow: 0.40, redness: 0.2, dizzy: 0, sweat: 0 },
  attack:     { eyeScale: 1.20, eyeOpen: 0.90, pupilShift: 2.5, browAngle:  0.35, mouthCurve: -0.40, mouthOpen: 0.70, glow: 0.80, redness: 0.6, dizzy: 0, sweat: 0 },
  angry:      { eyeScale: 1.35, eyeOpen: 0.80, pupilShift: 3.0, browAngle:  0.50, mouthCurve: -0.80, mouthOpen: 1.00, glow: 1.00, redness: 1.0, dizzy: 0, sweat: 0.3 },
  surprised:  { eyeScale: 1.25, eyeOpen: 1.40, pupilShift: 3.5, browAngle: -0.25, mouthCurve:  0.00, mouthOpen: 1.00, glow: 0.70, redness: 0.0, dizzy: 0, sweat: 0.8 },
  dizzy:      { eyeScale: 1.10, eyeOpen: 1.10, pupilShift: 0.0, browAngle:  0.00, mouthCurve: -0.50, mouthOpen: 0.40, glow: 0.30, redness: 0.2, dizzy: 1, sweat: 1 },
  sad:        { eyeScale: 0.95, eyeOpen: 0.60, pupilShift: 0.0, browAngle: -0.35, mouthCurve: -1.00, mouthOpen: 0.10, glow: 0.20, redness: 0.0, dizzy: 0, sweat: 0.4 }
};

const lerp = (a: number, b: number, k: number): number => a + (b - a) * k;

/** 五官锚点：每类角色（勇士 / 怪物）面部位置与基础尺寸不同，形状规则共用。 */
interface FaceAnchor {
  nearX: number;
  nearY: number;
  nearRx: number;
  nearRy: number;
  farX: number;
  farY: number;
  farRx: number;
  farRy: number;
  mouthX: number;
  mouthY: number;
  mouthR: number;
  sweatX: number;
  sweatY: number;
  browY: number;
}

/** 两个十六进制颜色按 t 线性混合，用于瞳孔从墨色渐变为怒气红。 */
function mixColor(a: string, b: string, t: number): string {
  const pa = parseInt(a.slice(1), 16);
  const pb = parseInt(b.slice(1), 16);
  const ch = (sh: number): number => (pa >> sh) & 255;
  const rh = (sh: number): number => (pb >> sh) & 255;
  const m = (sh: number): number => Math.round(lerp(ch(sh), rh(sh), Math.max(0, Math.min(1, t))));
  return `rgb(${m(16)},${m(8)},${m(0)})`;
}

/** 两组表情参数按进度 k（0→1）插值，缓动用 easeOutCubic 让切换有弹性。 */
function mixFace(a: FaceParams, b: FaceParams, k: number): FaceParams {
  const e = 1 - Math.pow(1 - k, 3);
  return {
    eyeScale: lerp(a.eyeScale, b.eyeScale, e),
    eyeOpen: lerp(a.eyeOpen, b.eyeOpen, e),
    pupilShift: lerp(a.pupilShift, b.pupilShift, e),
    browAngle: lerp(a.browAngle, b.browAngle, e),
    mouthCurve: lerp(a.mouthCurve, b.mouthCurve, e),
    mouthOpen: lerp(a.mouthOpen, b.mouthOpen, e),
    glow: lerp(a.glow, b.glow, e),
    redness: lerp(a.redness, b.redness, e),
    dizzy: lerp(a.dizzy, b.dizzy, e),
    sweat: lerp(a.sweat, b.sweat, e)
  };
}

interface Fighter {
  kind: Side;
  role: Role | null;
  monster: Monster | null;
  anim: Anim;
  blink: number;
  /** 角色贴图；未加载完成或加载失败时为 null，回退到矢量绘制。 */
  img: HTMLImageElement | null;
  imgSrc: string;
  /** 当前表情状态，支持平滑过渡动画。 */
  expression: ExpressionState;
}

const ATTACK_MS = 420;
const HIT_MS = 320;

function hexToRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/** 固定种子伪随机：同一击的碎屑形状稳定，不会逐帧抖动。 */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function shade(hex: string, amount: number): string {
  const [r, g, b] = hexToRgb(hex);
  const mix = (c: number) => Math.max(0, Math.min(255, Math.round(amount < 0 ? c * (1 + amount) : c + (255 - c) * amount)));
  return `rgb(${mix(r)},${mix(g)},${mix(b)})`;
}

/** 圆角矩形路径（避免依赖 roundRect 的浏览器兼容性）。 */
function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number): void {
  const rr = Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2);
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}

function ellipse(ctx: CanvasRenderingContext2D, x: number, y: number, rx: number, ry: number): void {
  ctx.beginPath();
  ctx.ellipse(x, y, Math.max(0.1, rx), Math.max(0.1, ry), 0, 0, Math.PI * 2);
}

/**
 * 2.5D 战斗场景：全部用 Canvas 2D 绘制，靠分层视差、透视地面、
 * 受光渐变与 3/4 侧身角色塑造立体感，不使用 WebGL 或任何 3D 模型。
 */
export class BattleScene2D {
  private readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private readonly resizeObserver: ResizeObserver;
  private readonly hero: Fighter = { kind: 'hero', role: null, monster: null, anim: { kind: 'idle', start: 0 }, blink: 0, img: null, imgSrc: '', expression: { from: 'neutral', to: 'neutral', start: 0 } };
  private readonly monster: Fighter = { kind: 'monster', role: null, monster: null, anim: { kind: 'idle', start: 0 }, blink: 0, img: null, imgSrc: '', expression: { from: 'neutral', to: 'neutral', start: 0 } };
  private width = 800;
  private height = 400;
  private dpr = 1;
  private frameId = 0;
  private disposed = false;
  private paused = false;
  private impacts: Impact[] = [];
  private impactSeq = 0;
  private celebration: Celebration | null = null;
  private shakeUntil = 0;
  private shakeAmp = 0;
  /** 攻击时的屏幕震动效果 */
  private attackShakeUntil = 0;
  private attackShakeAmp = 0;
  private lastFrame = 0;
  private fpsSkip = 0;
  private readonly startedAt = performance.now();
  private readonly onVisibility = (): void => {
    this.paused = document.hidden;
    if (!this.paused && !this.frameId) this.frameId = requestAnimationFrame(this.loop);
  };

  onModelReady?: (side: Side) => void;

  constructor(container: HTMLElement) {
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'scene-canvas-2d';
    const ctx = this.canvas.getContext('2d');
    if (!ctx) throw new Error('Canvas 2D unavailable');
    this.ctx = ctx;
    container.appendChild(this.canvas);

    this.resizeObserver = new ResizeObserver(() => this.resize(container));
    this.resize(container);
    this.resizeObserver.observe(container);
    document.addEventListener('visibilitychange', this.onVisibility);
    this.frameId = requestAnimationFrame(this.loop);
  }

  private resize(container: HTMLElement): void {
    this.width = Math.max(320, container.clientWidth);
    this.height = Math.max(220, container.clientHeight);
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.canvas.width = Math.round(this.width * this.dpr);
    this.canvas.height = Math.round(this.height * this.dpr);
    this.canvas.style.width = `${this.width}px`;
    this.canvas.style.height = `${this.height}px`;
  }

  setHero(role: Role): void {
    this.hero.role = role;
    this.loadSprite(this.hero, heroImageName(role));
  }

  setMonster(monster: Monster): void {
    this.monster.monster = monster;
    this.loadSprite(this.monster, monsterImageName(monster));
  }

  /**
   * 加载角色贴图。贴图只是外观：加载失败时保留矢量绘制，
   * 因此无论成败都通知 onModelReady，界面不会卡在加载提示上。
   */
  private loadSprite(f: Fighter, src: string): void {
    f.img = null;
    f.imgSrc = src;
    void loadCharacterImage(src).then((img) => {
      if (this.disposed || f.imgSrc !== src) return;
      f.img = img;
      this.onModelReady?.(f.kind);
    });
  }

  /**
   * 设置角色表情（带 150ms 平滑过渡）。一次性表情（attack/surprised/dizzy）
   * 会在停留 TRANSIENT_HOLD_MS 后自动回落到 determined（勇士）或 neutral（怪物）。
   */
  private setExpression(f: Fighter, to: Expression, now: number): void {
    if (f.expression.to === to && now - f.expression.start < EXPRESSION_TRANSITION_MS) return;
    // 过渡未完成时，从当前插值表情继续，避免表情跳变
    f.expression = { from: f.expression.to, to, start: now };
  }

  /**
   * 计算某角色当前帧应显示的表情：
   * 处于过渡期则做 from → to 的贝塞尔缓动（此处只返回目标，插值在绘制层用 mix 完成），
   * 过渡完成且是一次性表情且停留超时，则回落到常态表情。
   */
  private resolveExpression(f: Fighter, now: number): Expression {
    const st = f.expression;
    if (now - st.start >= EXPRESSION_TRANSITION_MS) {
      // 过渡完成，st.from 可以推进为 st.to
      if (st.from !== st.to) st.from = st.to;
      // 一次性表情超时回落
      if (TRANSIENT_EXPRESSIONS.has(st.to) && now - st.start >= TRANSIENT_HOLD_MS) {
        const base: Expression = f.kind === 'hero' ? 'determined' : 'neutral';
        st.to = base;
        st.start = now;
        return base;
      }
      return st.to;
    }
    return st.to;
  }

  /** 当前表情的过渡进度 0→1（用于绘制层的插值混合）。 */
  private expressionBlend(f: Fighter, now: number): number {
    const k = (now - f.expression.start) / EXPRESSION_TRANSITION_MS;
    return Math.max(0, Math.min(1, k));
  }

  heroAttack(power: AttackPower = 'normal'): void {
    const now = performance.now();
    this.hero.anim = { kind: 'attack', start: now };
    this.setExpression(this.hero, power === 'crit' ? 'angry' : 'attack', now);
    // 暴击攻击的蓄力表情切换更快、震屏更猛
    if (power === 'crit') {
      this.hero.expression.start = now - EXPRESSION_TRANSITION_MS * 0.5; // 过渡提前完成一半
      this.attackShakeUntil = now + 220;
      this.attackShakeAmp = 6.5;
    } else {
      this.attackShakeUntil = now + 120;
      this.attackShakeAmp = 4;
    }
  }

  monsterAttack(power: AttackPower = 'normal'): void {
    const now = performance.now();
    this.monster.anim = { kind: 'attack', start: now };
    this.setExpression(this.monster, power === 'crit' ? 'angry' : 'attack', now);
    if (power === 'crit') {
      this.monster.expression.start = now - EXPRESSION_TRANSITION_MS * 0.5;
      this.attackShakeUntil = now + 220;
      this.attackShakeAmp = 6.5;
    } else {
      this.attackShakeUntil = now + 120;
      this.attackShakeAmp = 4;
    }
  }

  /**
   * 受击反馈。除原有的受击闪白外，额外生成一整套蜡笔风打击特效：
   * 冲击环、碎屑、集中线、伤害数字，并让画面轻微震动。
   * 表情按强度区分：普通受击 → surprised（惊讶瞪眼），暴击受击 → dizzy（晕头转向）。
   */
  hit(side: Side, opts?: { crit?: boolean; damage?: number }): void {
    const fighter = side === 'hero' ? this.hero : this.monster;
    const now = performance.now();
    fighter.anim = { kind: 'hit', start: now };
    const crit = Boolean(opts?.crit);
    this.setExpression(fighter, crit ? 'dizzy' : 'surprised', now);
    this.impacts.push({
      side,
      start: now,
      crit,
      damage: opts?.damage ?? 0,
      seed: (this.impactSeq++ * 2654435761) % 4294967296
    });
    if (this.impacts.length > MAX_IMPACTS) this.impacts.splice(0, this.impacts.length - MAX_IMPACTS);
    this.shakeUntil = now + (crit ? 260 : 150);
    this.shakeAmp = crit ? 7 : 3.5;
  }

  /** 胜利庆祝：怪物淡出缩小消失 + 纸屑飘落，勇士小幅跳跃欢呼。 */
  celebrate(): void {
    const now = performance.now();
    this.celebration = { start: now, seed: (this.impactSeq++ * 2654435761) % 4294967296 };
    this.hero.anim = { kind: 'attack', start: now };
    this.setExpression(this.hero, 'excited', now);
  }

  /** 失败动画：角色低头沮丧，背景变暗，飘落碎屑。 */
  defeat(): void {
    const now = performance.now();
    this.hero.anim = { kind: 'hit', start: now };
    this.setExpression(this.hero, 'sad', now);
    this.setExpression(this.monster, 'happy', now);
    this.shakeUntil = now + 300;
    this.shakeAmp = 8;
  }

  dispose(): void {
    this.disposed = true;
    cancelAnimationFrame(this.frameId);
    this.resizeObserver.disconnect();
    document.removeEventListener('visibilitychange', this.onVisibility);
    this.canvas.remove();
  }

  private loop = (now: number): void => {
    if (this.disposed || this.paused) {
      this.frameId = 0;
      return;
    }
    // 帧率自适应：连续两帧超过 ~28ms 说明设备吃力，特效降到 30fps 渲染，
    // 避免手机端连打时发热掉帧。
    const delta = this.lastFrame ? now - this.lastFrame : 16;
    this.lastFrame = now;
    if (delta > 28) this.fpsSkip = Math.min(2, this.fpsSkip + 1);
    else if (delta < 20) this.fpsSkip = 0;
    if (this.fpsSkip === 2 && (now & 1) === 0) {
      this.frameId = requestAnimationFrame(this.loop);
      return;
    }
    this.draw(now);
    this.frameId = requestAnimationFrame(this.loop);
  };

  private draw(now: number): void {
    const ctx = this.ctx;
    const { width: w, height: h } = this;
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const t = (now - this.startedAt) / 1000;
    this.impacts = this.impacts.filter((i) => now - i.start < (i.crit ? CRIT_IMPACT_MS : IMPACT_MS));

    // 命中震屏：衰减抖动整幅画面，只抖画面不动画布尺寸
    let shakeX = 0;
    let shakeY = 0;
    if (now < this.shakeUntil) {
      const k = (this.shakeUntil - now) / 150;
      const amp = this.shakeAmp * Math.min(1, k);
      shakeX = Math.sin(now / 18) * amp;
      shakeY = Math.cos(now / 13) * amp * 0.6;
      ctx.translate(shakeX, shakeY);
    }

    // 攻击震屏：更激进的屏幕震动效果
    let attackShakeX = 0;
    let attackShakeY = 0;
    if (now < this.attackShakeUntil) {
      const k = (this.attackShakeUntil - now) / 120;
      const amp = this.attackShakeAmp * Math.sin(Math.PI * k);
      attackShakeX = Math.sin(now / 10) * amp;
      attackShakeY = Math.cos(now / 7) * amp * 0.5;
      ctx.translate(attackShakeX, attackShakeY);
    }

    this.drawSky(w, h);
    this.drawFarLayer(w, h, t);
    this.drawGround(w, h);

    const groundY = h * 0.76;
    const unit = Math.min(h / 300, w / 480) * 1.05;
    const heroX = w * 0.26;
    const monsterX = w * 0.74;

    this.drawShadow(heroX, groundY, 42 * unit, t, 0);
    if (!this.celebration) this.drawShadow(monsterX, groundY, 46 * unit, t, 1.7);

    if (now < this.shakeUntil) this.drawCritFlash(w, h, now);

    this.drawFighter(this.hero, heroX, groundY, unit, 1, now);
    // 庆祝期间怪物淡出旋转缩小直至消失，地面阴影同步隐藏
    const celeb = this.celebration;
    if (celeb && now - celeb.start < CELEBRATE_MS) {
      const p = (now - celeb.start) / CELEBRATE_MS;
      const ctxSave = this.ctx;
      ctxSave.save();
      ctxSave.globalAlpha = Math.max(0, 1 - p * 1.25);
      ctxSave.translate(monsterX, groundY);
      ctxSave.rotate(p * 1.4);
      ctxSave.scale(Math.max(0.02, 1 - p), Math.max(0.02, 1 - p));
      ctxSave.translate(-monsterX, -groundY);
      this.drawFighter(this.monster, monsterX, groundY, unit, -1, now);
      ctxSave.restore();
    } else if (!celeb) {
      this.drawFighter(this.monster, monsterX, groundY, unit, -1, now);
    }
    if (celeb) this.drawConfetti(w, h, now, celeb);
    this.drawForeground(w, h, t);
    this.drawImpacts(heroX, monsterX, groundY, unit, now);
  }

  /** 蜡笔风纸屑：庆祝期间从上飘落，颜色取游戏蜡笔色板，固定种子稳定。 */
  private drawConfetti(w: number, h: number, now: number, celeb: Celebration): void {
    const p = (now - celeb.start) / CELEBRATE_MS;
    if (p >= 1) return;
    const ctx = this.ctx;
    // 简易可复现伪随机（mulberry32 单步演进）
    let state = celeb.seed;
    const rand = () => {
      state = (state + 0x6d2b79f5) | 0;
      let z = state;
      z = Math.imul(z ^ (z >>> 15), z | 1);
      z ^= z + Math.imul(z ^ (z >>> 7), z | 61);
      return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
    };
    const colors = ['#ffd166', '#e05a4f', '#8ad4bc', '#7f9cf5', '#f7a541', '#f2c94c'];
    const count = 42;
    for (let i = 0; i < count; i++) {
      const x0 = rand() * w;
      const size = 4 + rand() * 5;
      const fall = rand() * 0.5 + 0.55;   // 每片下落速度系数
      const sway = 12 + rand() * 26;      // 左右摆幅
      const phase = rand() * Math.PI * 2;
      const delay = rand() * 0.35;
      const local = Math.max(0, Math.min(1, (p - delay) / (1 - delay)));
      if (local <= 0) continue;
      const y = -20 + local * (h + 60) * fall;
      const x = x0 + Math.sin(local * 5 + phase) * sway;
      const rot = local * (rand() * 6 + 3) * (rand() > 0.5 ? 1 : -1);
      ctx.save();
      ctx.globalAlpha = local > 0.85 ? Math.max(0, (1 - local) / 0.15) : 1;
      ctx.translate(x, y);
      ctx.rotate(rot);
      ctx.fillStyle = colors[i % colors.length];
      // 小蜡笔矩形（无贝塞尔，微歪斜更像小朋友剪的纸片）
      ctx.fillRect(-size / 2 + (rand() - 0.5) * 2, -size / 3, size, size * 0.66);
      ctx.strokeStyle = CRAYON_INK;
      ctx.lineWidth = 1.1;
      ctx.strokeRect(-size / 2 + (rand() - 0.5) * 2, -size / 3, size, size * 0.66);
      ctx.restore();
    }
  }

  /** 天空渐变 + 柔光，奠定卡通插画基调。 */
  private drawSky(w: number, h: number): void {
    const ctx = this.ctx;
    const sky = ctx.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0, '#28427d');
    sky.addColorStop(0.42, '#5b82bd');
    sky.addColorStop(0.78, '#a9cbe8');
    sky.addColorStop(1, '#d9e9f4');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);

    const glow = ctx.createRadialGradient(w * 0.5, h * 0.2, 0, w * 0.5, h * 0.2, h * 0.75);
    glow.addColorStop(0, 'rgba(255,240,190,0.34)');
    glow.addColorStop(1, 'rgba(255,240,190,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);
  }

  /** 远景视差：云与山峦以不同速度缓慢漂移，制造深度。 */
  private drawFarLayer(w: number, h: number, t: number): void {
    const ctx = this.ctx;
    const drift = (t * 5) % (w + 300);
    ctx.save();
    ctx.globalAlpha = 0.5;
    ctx.fillStyle = '#e8f3fb';
    for (let i = 0; i < 4; i++) {
      const x = ((drift * 0.6 + i * 310) % (w + 320)) - 160;
      const y = h * (0.16 + (i % 2) * 0.09);
      const s = h / 400;
      ellipse(ctx, x, y, 48 * s, 15 * s);
      ellipse(ctx, x + 32 * s, y - 8 * s, 34 * s, 18 * s);
      ellipse(ctx, x - 34 * s, y - 5 * s, 30 * s, 14 * s);
      ctx.fill();
    }
    ctx.restore();

    // 远山（更淡更慢）
    ctx.save();
    ctx.globalAlpha = 0.32;
    ctx.fillStyle = '#314d80';
    ctx.beginPath();
    ctx.moveTo(0, h);
    const base = h * 0.7;
    const off1 = (t * 2) % 260;
    for (let x = -260; x <= w + 260; x += 130) {
      ctx.lineTo(x - off1, base);
      ctx.lineTo(x - off1 + 65, base - h * 0.17);
      ctx.lineTo(x - off1 + 130, base);
    }
    ctx.lineTo(w, h);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // 近山（更深更快）
    ctx.save();
    ctx.globalAlpha = 0.42;
    ctx.fillStyle = '#243b68';
    ctx.beginPath();
    ctx.moveTo(0, h);
    const off2 = (t * 4) % 210;
    for (let x = -210; x <= w + 210; x += 105) {
      ctx.lineTo(x - off2, h * 0.79);
      ctx.lineTo(x - off2 + 52, h * 0.79 - h * 0.12);
      ctx.lineTo(x - off2 + 105, h * 0.79);
    }
    ctx.lineTo(w, h);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  /** 透视地面：顶部椭圆 + 梯形侧面，配合同心纹路营造 2.5D 深度。 */
  private drawGround(w: number, h: number): void {
    const ctx = this.ctx;
    const topY = h * 0.74;
    const rx = w * 0.46;
    const ry = h * 0.075;
    const depth = h * 0.12;

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(w / 2 - rx, topY);
    ctx.lineTo(w / 2 - rx * 0.88, topY + depth);
    ctx.quadraticCurveTo(w / 2, topY + depth + ry * 0.9, w / 2 + rx * 0.88, topY + depth);
    ctx.lineTo(w / 2 + rx, topY);
    ctx.closePath();
    const side = ctx.createLinearGradient(0, topY, 0, topY + depth + ry);
    side.addColorStop(0, '#3d5f9c');
    side.addColorStop(1, '#1e335e');
    ctx.fillStyle = side;
    ctx.fill();

    ellipse(ctx, w / 2, topY, rx, ry);
    const top = ctx.createLinearGradient(0, topY - ry, 0, topY + ry);
    top.addColorStop(0, '#cfe0ee');
    top.addColorStop(1, '#8fb0d2');
    ctx.fillStyle = top;
    ctx.fill();

    ctx.strokeStyle = 'rgba(255,255,255,0.34)';
    ctx.lineWidth = 1.5;
    for (let i = 1; i <= 3; i++) {
      ellipse(ctx, w / 2, topY, rx * (0.3 + i * 0.19), ry * (0.3 + i * 0.19));
      ctx.stroke();
    }
    ctx.restore();
  }

  /** 角色脚下的椭圆阴影 + 光环。 */
  private drawShadow(x: number, y: number, rx: number, t: number, phase: number): void {
    const ctx = this.ctx;
    ctx.save();
    ellipse(ctx, x, y, rx, rx * 0.26);
    ctx.fillStyle = 'rgba(20,38,72,0.28)';
    ctx.fill();

    const pulse = 1 + Math.sin(t * 2 + phase) * 0.04;
    ellipse(ctx, x, y, rx * 0.82 * pulse, rx * 0.22 * pulse);
    ctx.strokeStyle = 'rgba(190,224,255,0.85)';
    ctx.lineWidth = 2.5;
    ctx.stroke();
    ctx.restore();
  }

  private drawFighter(f: Fighter, x: number, groundY: number, unit: number, facing: 1 | -1, now: number): void {
    const ctx = this.ctx;
    const t = (now - this.startedAt) / 1000;
    const elapsed = (now - f.anim.start) / 1000;
    let dx = 0;
    let lean = 0;
    let flash = 0;

    // 表情状态机：过渡期内做 from→to 参数插值，动画结束后一次性表情自动回落
    this.resolveExpression(f, now);
    const st = f.expression;
    const blend = this.expressionBlend(f, now);
    const face = mixFace(FACE_TABLE[st.from], FACE_TABLE[st.to], blend);

    if (f.anim.kind === 'attack' && elapsed < ATTACK_MS / 1000) {
      const p = elapsed / (ATTACK_MS / 1000);
      const lunge = Math.sin(p * Math.PI);
      dx = facing * lunge * 34 * unit;
      lean = facing * lunge * 0.16;
    } else if (f.anim.kind === 'hit' && elapsed < HIT_MS / 1000) {
      const p = elapsed / (HIT_MS / 1000);
      dx = -facing * Math.sin(p * Math.PI) * 14 * unit;
      lean = -facing * Math.sin(p * Math.PI) * 0.2;
      flash = (1 - p) * 0.7;
    }

    const bob = Math.sin(t * 2.2 + (f.kind === 'hero' ? 0 : 1.3)) * 2.6 * unit;
    let dynScale = 1 + Math.sin(t * 2.2 + (f.kind === 'hero' ? 0 : 1.3)) * 0.012;

    // Dynamic scaling for combat states
    if (f.anim.kind === 'attack' && elapsed < ATTACK_MS / 1000) {
      const p = elapsed / (ATTACK_MS / 1000);
      // Character expands during attack charge
      dynScale = dynScale * (1 + Math.sin(p * Math.PI) * 0.08);
    } else if (f.anim.kind === 'hit' && elapsed < HIT_MS / 1000) {
      const p = elapsed / (HIT_MS / 1000);
      // Character shrinks and pulses during hit
      dynScale = dynScale * (1 - Math.sin(p * Math.PI) * 0.15);
    }

    // 晕眩表情带轻微站立摇晃
    if (face.dizzy > 0.05) {
      lean += Math.sin(now / 90) * 0.06 * face.dizzy;
    }

    const blink = Math.sin(t * 1.7 + (f.kind === 'hero' ? 0.4 : 2)) > 0.985;

    ctx.save();
    ctx.translate(x + dx, groundY + bob);
    ctx.rotate(lean);
    // 矢量角色水平略压缩以形成 3/4 侧身体型透视；贴图本身已有造型，不再压缩
    const squash = f.img ? 1 : 0.9;
    ctx.scale(facing * unit * dynScale * squash, unit * dynScale);

    if (f.kind === 'hero' && f.role) this.drawBody(f, face, st, blend, t, blink, flash);
    if (f.kind === 'monster' && f.monster) this.drawBody(f, face, st, blend, t, blink, flash);

    ctx.restore();

    // 攻击弧线画在世界坐标，跟随突进后的位置。
    if (f.anim.kind === 'attack' && elapsed < ATTACK_MS / 1000) {
      this.drawSlash(x + dx + facing * 42 * unit, groundY - 62 * unit, facing, elapsed / (ATTACK_MS / 1000), f.kind);
    }
    if (f.anim.kind === 'hit' && elapsed < HIT_MS / 1000) {
      this.drawHitStars(x + dx, groundY - 76 * unit, elapsed / (HIT_MS / 1000));
    }
  }

  /**
   * 优先画角色贴图；贴图缺失或加载失败时回退到矢量绘制。
   * 贴图本身不能变形，所以在贴图上叠画表情符号（怒气十字、汗滴、晕圈），
   * 叠画强度同样走插值，因此表情切换时符号也是渐显渐隐的。
   */
  private drawBody(
    f: Fighter,
    face: FaceParams,
    st: ExpressionState,
    blend: number,
    t: number,
    blink: boolean,
    flash: number
  ): void {
    const ctx = this.ctx;
    if (f.img) {
      const box = characterBBox(f.img);
      // 贴图按内容高度对齐到场景人物尺度，脚部贴地
      const targetH = f.kind === 'hero' ? 178 : 156;
      const k = targetH / box.h;
      const w = box.w * k;
      ctx.drawImage(f.img, box.x, box.y, box.w, box.h, -w / 2, -targetH, w, targetH);
      if (flash > 0) {
        ctx.globalAlpha = flash;
        ctx.fillStyle = '#fff';
        ellipse(ctx, 0, -targetH / 2, w * 0.55, targetH * 0.55);
        ctx.fill();
        ctx.globalAlpha = 1;
      }
      // 贴图模式：用蜡笔风情绪符号表达表情（怒气/汗滴/晕圈/斗志）
      this.drawMoodMarks(ctx, face, targetH, f.kind, t);
      void blink;
      void st;
      void blend;
      return;
    }
    if (f.kind === 'hero' && f.role) this.drawHero(f.role, face, t, blink, flash);
    if (f.kind === 'monster' && f.monster) this.drawMonster(f.monster, face, t, blink, flash);
  }

  /**
   * 蜡笔风情绪符号（贴图模式的替代表情）：
   * 怒气 = 额头十字青筋；惊讶 = 侧边汗滴；晕眩 = 头顶旋转圈；进攻/兴奋 = 眼部斗志火花。
   * 全部按 face 的数值强度渐显，切换时不会硬跳。
   */
  private drawMoodMarks(ctx: CanvasRenderingContext2D, face: FaceParams, targetH: number, kind: Side, t: number): void {
    const topY = -targetH + 14;
    const ink = CRAYON_INK;

    // 怒气十字青筋
    if (face.redness > 0.25) {
      const a = Math.min(1, (face.redness - 0.25) / 0.75);
      ctx.save();
      ctx.globalAlpha = a;
      ctx.strokeStyle = '#c8452f';
      ctx.lineWidth = 2.2;
      ctx.lineCap = 'round';
      const cx = -18;
      const cy = topY + 10;
      ctx.beginPath();
      ctx.moveTo(cx - 5, cy - 5); ctx.lineTo(cx - 1.5, cy - 1.5);
      ctx.moveTo(cx + 5, cy - 5); ctx.lineTo(cx + 1.5, cy - 1.5);
      ctx.moveTo(cx - 5, cy + 5); ctx.lineTo(cx - 1.5, cy + 1.5);
      ctx.moveTo(cx + 5, cy + 5); ctx.lineTo(cx + 1.5, cy + 1.5);
      ctx.stroke();
      ctx.restore();
    }

    // 汗滴
    if (face.sweat > 0.2) {
      const a = Math.min(1, (face.sweat - 0.2) / 0.8);
      ctx.save();
      ctx.globalAlpha = a * 0.9;
      ctx.fillStyle = '#9ed3f0';
      ctx.strokeStyle = ink;
      ctx.lineWidth = 1.4;
      const sx = kind === 'hero' ? 26 : -28;
      const sy = topY + 22 + Math.sin(t * 6) * 1.5;
      ctx.beginPath();
      ctx.moveTo(sx, sy - 7);
      ctx.quadraticCurveTo(sx + 5, sy, sx, sy + 4);
      ctx.quadraticCurveTo(sx - 5, sy, sx, sy - 7);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    // 晕眩旋转圈
    if (face.dizzy > 0.2) {
      const a = Math.min(1, (face.dizzy - 0.2) / 0.8);
      ctx.save();
      ctx.globalAlpha = a * 0.85;
      ctx.strokeStyle = '#7f9cf5';
      ctx.lineWidth = 2;
      ctx.lineCap = 'round';
      const cx = 0;
      const cy = topY - 2;
      const spin = t * 4;
      ctx.beginPath();
      for (let i = 0; i <= 26; i++) {
        const th = spin + i * 0.55;
        const r = 2 + i * 0.62;
        const px = cx + Math.cos(th) * r;
        const py = cy + Math.sin(th) * r * 0.45;
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.stroke();
      ctx.restore();
    }

    // 斗志火花（攻击/兴奋）
    if (face.glow > 0.55) {
      const a = Math.min(1, (face.glow - 0.55) / 0.45);
      ctx.save();
      ctx.globalAlpha = a * 0.85;
      ctx.strokeStyle = '#ffe9a8';
      ctx.lineWidth = 2;
      ctx.lineCap = 'round';
      const cx = kind === 'hero' ? 30 : -32;
      const cy = topY + 30;
      for (let i = 0; i < 3; i++) {
        const ang = -0.9 + i * 0.55 + Math.sin(t * 7 + i) * 0.08;
        const r0 = 4 + Math.sin(t * 9 + i * 2) * 1.5;
        const r1 = r0 + 8;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(ang) * r0, cy + Math.sin(ang) * r0);
        ctx.lineTo(cx + Math.cos(ang) * r1, cy + Math.sin(ang) * r1);
        ctx.stroke();
      }
      ctx.restore();
    }
  }

  /** 勇士：Q 版卡通造型，3/4 侧身靠五官偏移与单侧高光表现。 */
  private drawHero(role: Role, face: FaceParams, t: number, blink: boolean, flash: number): void {
    const ctx = this.ctx;
    const body = cssColor(role.color);
    const accent = cssColor(role.accent);
    const capeSwing = Math.sin(t * 2.6) * 0.06;

    // 披风（在身体后面）
    ctx.save();
    ctx.rotate(-capeSwing);
    ctx.beginPath();
    ctx.moveTo(-14, -104);
    ctx.quadraticCurveTo(-46, -60, -38, -6);
    ctx.lineTo(-2, -12);
    ctx.quadraticCurveTo(-12, -62, -6, -104);
    ctx.closePath();
    ctx.fillStyle = shade(body, -0.32);
    ctx.fill();
    ctx.restore();

    // 腿
    ctx.fillStyle = '#2f3b57';
    roundRect(ctx, -16, -30, 13, 30, 5); ctx.fill();
    roundRect(ctx, 4, -30, 13, 30, 5); ctx.fill();
    ctx.fillStyle = '#22304a';
    roundRect(ctx, -19, -6, 18, 8, 4); ctx.fill();
    roundRect(ctx, 3, -6, 18, 8, 4); ctx.fill();

    // 身体（带渐变体现体积）
    const grad = ctx.createLinearGradient(-22, -100, 22, -28);
    grad.addColorStop(0, shade(body, 0.22));
    grad.addColorStop(0.55, body);
    grad.addColorStop(1, shade(body, -0.28));
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(-20, -96);
    ctx.quadraticCurveTo(-26, -62, -18, -30);
    ctx.lineTo(18, -30);
    ctx.quadraticCurveTo(26, -62, 20, -96);
    ctx.closePath();
    ctx.fill();

    // 腰带 / 胸徽
    ctx.fillStyle = accent;
    roundRect(ctx, -20, -52, 40, 7, 3); ctx.fill();
    ctx.beginPath();
    ctx.moveTo(0, -88); ctx.lineTo(8, -79); ctx.lineTo(0, -70); ctx.lineTo(-8, -79);
    ctx.closePath();
    ctx.fill();

    // 手臂 + 武器（右手持剑指向对手）
    ctx.save();
    ctx.translate(20, -84);
    ctx.rotate(-0.35 + Math.sin(t * 2.6) * 0.04);
    ctx.fillStyle = body;
    roundRect(ctx, 0, 0, 12, 34, 6); ctx.fill();
    ctx.fillStyle = shade(cssColor(0xffd8b1), -0.04);
    ellipse(ctx, 7, 34, 7, 7); ctx.fill();
    // 剑
    ctx.save();
    ctx.translate(7, 34);
    ctx.rotate(0.55);
    ctx.fillStyle = '#6b4a2f';
    roundRect(ctx, -3, -4, 6, 16, 2); ctx.fill();
    ctx.fillStyle = '#e8f1fb';
    ctx.beginPath();
    ctx.moveTo(-4, -10); ctx.lineTo(0, -58); ctx.lineTo(4, -10); ctx.closePath();
    ctx.fill();
    ctx.fillStyle = accent;
    roundRect(ctx, -10, -12, 20, 4, 2); ctx.fill();
    ctx.restore();
    ctx.restore();

    // 头
    const skin = '#ffd8b1';
    ctx.fillStyle = skin;
    ellipse(ctx, 0, -112, 25, 24); ctx.fill();
    // 耳朵（3/4 侧身：靠对手一侧更明显）
    ellipse(ctx, 19, -110, 6, 8); ctx.fill();

    // 五官偏向朝向侧（局部 +x），近大远小 + 凸出的鼻子 = 3/4 侧身
    ctx.fillStyle = shade(skin, -0.14);
    ctx.beginPath();
    ctx.moveTo(22, -111); ctx.lineTo(29, -106); ctx.lineTo(21, -102); ctx.closePath();
    ctx.fill();

    // 腮红先画，免得盖住嘴
    ctx.fillStyle = '#e79a8a';
    ellipse(ctx, 7, -104, 4, 2.5); ctx.fill();

    // 参数化面部：眼/嘴/眉/汗滴全部按插值后的 FaceParams 绘制，表情切换即形变
    this.paintFace(face, {
      nearX: 11, nearY: -114, nearRx: 4.2, nearRy: 5.2,
      farX: -5, farY: -114, farRx: 2.8, farRy: 4.4,
      mouthX: 8, mouthY: -99, mouthR: 6.5,
      sweatX: 26, sweatY: -128,
      browY: -121
    }, blink, t, 'hero');

    this.drawHeroHeadgear(role, face, t);

    if (flash > 0) {
      ctx.globalAlpha = flash;
      ctx.fillStyle = '#fff';
      ellipse(ctx, 0, -84, 30, 82); ctx.fill();
      ctx.globalAlpha = 1;
    }
  }

  /**
   * 参数化五官绘制（勇士与怪物共用）。
   * 所有形状都由 FaceParams 的连续数值生成，因此表情切换动画表现为平滑形变：
   * 眼睛大小/睁合、瞳孔位移与红瞳、眉毛倾角、嘴角弧度与张口、汗滴、晕眩蚊香眼。
   */
  private paintFace(
    face: FaceParams,
    a: FaceAnchor,
    blink: boolean,
    t: number,
    kind: Side
  ): void {
    const ctx = this.ctx;
    const ink = '#26324a';
    const eyeK = face.eyeScale;
    const openK = face.eyeOpen;
    // 局部 +x 在勇士与怪物两侧都指向对手（怪物整体经 facing=-1 镜像），故瞳孔恒向 +x
    void kind;
    const dir = 1;

    // 眨眼：闭眼横线，表情过渡期间若正好眨眼则以眨眼为准
    if (blink && face.dizzy < 0.5) {
      ctx.fillStyle = ink;
      ctx.fillRect(a.nearX - a.nearRx, a.nearY, a.nearRx * 2, 2);
      ctx.fillRect(a.farX - a.farRx, a.farY, a.farRx * 2, 2);
      return;
    }

    // 1) 眼白：睁眼程度 >1 瞪大、<1 眯起
    const nearRy = a.nearRy * eyeK * openK;
    const farRy = a.farRy * eyeK * openK;
    const nearRx = a.nearRx * eyeK;
    const farRx = a.farRx * eyeK;

    // 晕眩：正常眼与蚊香眼按 dizzy 强度叠化
    ctx.save();
    ctx.globalAlpha = 1 - face.dizzy * 0.85;
    ctx.fillStyle = '#fff';
    ellipse(ctx, a.nearX, a.nearY, nearRx, nearRy); ctx.fill();
    ellipse(ctx, a.farX, a.farY, farRx, farRy); ctx.fill();
    ctx.restore();

    // 2) 瞳孔：向对手方向偏移，颜色按 redness 从墨色过渡到红
    const pupilColor = mixColor(ink, '#d23b28', face.redness);
    const pupilRy = Math.max(1.2, nearRy * 0.62);
    ctx.fillStyle = pupilColor;
    ellipse(ctx, a.nearX + dir * face.pupilShift, a.nearY, Math.max(1.2, nearRx * 0.6), pupilRy); ctx.fill();
    ellipse(ctx, a.farX + dir * face.pupilShift * 0.7, a.farY, Math.max(1, farRx * 0.6), Math.max(1, farRy * 0.6)); ctx.fill();

    // 3) 眼中高光（斗志/兴奋）
    if (face.glow > 0.05) {
      ctx.save();
      ctx.globalAlpha = face.glow;
      ctx.fillStyle = '#fff8dc';
      ellipse(ctx, a.nearX + dir * face.pupilShift + 1.4, a.nearY - nearRy * 0.45, 1.5, 1.9); ctx.fill();
      ctx.restore();
    }

    // 4) 眉毛：browAngle 正值为怒目（内侧压低），负值为担忧/沮丧（外侧压低）
    if (Math.abs(face.browAngle) > 0.04) {
      ctx.save();
      ctx.strokeStyle = ink;
      ctx.lineWidth = 2.2;
      ctx.lineCap = 'round';
      const half = nearRx * 1.35;
      const slant = face.browAngle * nearRx * 1.1;
      // 近眉：朝对手一侧
      ctx.beginPath();
      ctx.moveTo(a.nearX - half, a.browY - slant);
      ctx.lineTo(a.nearX + half, a.browY + slant * 0.35);
      ctx.stroke();
      // 远眉
      ctx.beginPath();
      ctx.moveTo(a.farX - half * 0.8, a.browY + slant * 0.15);
      ctx.lineTo(a.farX + half * 0.8, a.browY + slant * 0.6);
      ctx.stroke();
      ctx.restore();
    }

    // 5) 嘴：mouthCurve 控制嘴角上下（二次曲线的控制点），mouthOpen 叠加张口
    ctx.save();
    ctx.strokeStyle = ink;
    ctx.lineWidth = 1.9;
    ctx.lineCap = 'round';
    const mr = a.mouthR;
    const ctrlY = a.mouthY + face.mouthCurve * mr * 1.15;
    if (face.mouthOpen > 0.12) {
      // 张口：先填一个椭圆（惊讶/O 形嘴或怒吼）
      const oy = a.mouthY + 1 + face.mouthOpen * mr * 0.5;
      const orx = mr * (0.42 + face.mouthOpen * 0.28);
      const ory = mr * (0.2 + face.mouthOpen * 0.62);
      ctx.fillStyle = mixColor('#7c3a2e', '#3a1512', face.redness);
      ellipse(ctx, a.mouthX, oy, orx, ory); ctx.fill();
      ctx.stroke();
      // 张口时嘴角两端仍连上下唇线
      ctx.beginPath();
      ctx.moveTo(a.mouthX - orx, oy - 1);
      ctx.quadraticCurveTo(a.mouthX, ctrlY - ory * 0.6, a.mouthX + orx, oy - 1);
      ctx.stroke();
    } else {
      ctx.beginPath();
      ctx.moveTo(a.mouthX - mr, a.mouthY);
      ctx.quadraticCurveTo(a.mouthX, ctrlY, a.mouthX + mr, a.mouthY);
      ctx.stroke();
    }
    ctx.restore();

    // 6) 晕眩蚊香眼（dizzy 强度叠化）
    if (face.dizzy > 0.04) {
      ctx.save();
      ctx.globalAlpha = Math.min(1, face.dizzy);
      ctx.strokeStyle = '#5a6b8c';
      ctx.lineWidth = 1.5;
      ctx.lineCap = 'round';
      const spin = t * 5;
      const eyes: Array<[number, number, number, number]> = [
        [a.nearX, a.nearY, nearRx, nearRy],
        [a.farX, a.farY, farRx, farRy]
      ];
      for (let idx = 0; idx < eyes.length; idx++) {
        const [ex, ey, rx, ry] = eyes[idx];
        ctx.beginPath();
        for (let i = 0; i <= 18; i++) {
          const th = spin + idx * Math.PI + i * 0.72;
          const r = 0.8 + i * (rx / 12);
          const px = ex + Math.cos(th) * r;
          const py = ey + Math.sin(th) * r * (ry / rx);
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();
      }
      ctx.restore();
    }

    // 7) 汗滴：紧张/惊讶强度
    if (face.sweat > 0.08) {
      ctx.save();
      ctx.globalAlpha = Math.min(1, face.sweat);
      ctx.fillStyle = '#9ed3f0';
      ctx.strokeStyle = '#5a6b8c';
      ctx.lineWidth = 1.2;
      const wob = Math.sin(t * 7) * 1.4;
      ctx.beginPath();
      ctx.moveTo(a.sweatX, a.sweatY - 6 + wob);
      ctx.quadraticCurveTo(a.sweatX + 4.4, a.sweatY + wob, a.sweatX, a.sweatY + 4 + wob);
      ctx.quadraticCurveTo(a.sweatX - 4.4, a.sweatY + wob, a.sweatX, a.sweatY - 6 + wob);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }
  }

  /** 按角色 id 画不同头饰，呼应 3D 版里的 8 个英雄。 */
  private drawHeroHeadgear(role: Role, face: FaceParams, t: number): void {
    const ctx = this.ctx;
    const accent = cssColor(role.accent);
    switch (role.id) {
      case 'wizard': {
        ctx.fillStyle = cssColor(role.color);
        ctx.beginPath();
        ctx.moveTo(-26, -128); ctx.lineTo(2, -178); ctx.lineTo(26, -128); ctx.closePath();
        ctx.fill();
        ctx.fillStyle = accent;
        roundRect(ctx, -28, -133, 56, 8, 4); ctx.fill();
        ctx.fillStyle = '#ffe9a8';
        ellipse(ctx, 2, -152, 3, 3); ctx.fill();
        break;
      }
      case 'hero': {
        ctx.fillStyle = '#d94141';
        ctx.beginPath();
        ctx.moveTo(-25, -126); ctx.quadraticCurveTo(0, -142, 25, -126);
        ctx.lineTo(22, -134); ctx.quadraticCurveTo(0, -152, -22, -134); ctx.closePath();
        ctx.fill();
        ctx.fillStyle = accent;
        ctx.beginPath(); ctx.moveTo(0, -140); ctx.lineTo(5, -132); ctx.lineTo(0, -124); ctx.lineTo(-5, -132); ctx.closePath(); ctx.fill();
        break;
      }
      case 'astronaut': {
        ctx.fillStyle = 'rgba(190,220,245,0.55)';
        ellipse(ctx, 0, -112, 29, 28); ctx.fill();
        ctx.strokeStyle = cssColor(role.color);
        ctx.lineWidth = 4; ctx.stroke();
        ctx.fillStyle = '#f2f6fa';
        roundRect(ctx, -26, -140, 52, 12, 5); ctx.fill();
        break;
      }
      case 'detective': {
        ctx.fillStyle = '#333a45';
        roundRect(ctx, -27, -140, 54, 12, 4); ctx.fill();
        roundRect(ctx, -18, -164, 36, 27, 6); ctx.fill();
        ctx.fillStyle = accent;
        roundRect(ctx, -18, -145, 36, 5, 2); ctx.fill();
        ctx.strokeStyle = '#d9c178'; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.arc(26, -96, 8, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(32, -90); ctx.lineTo(38, -84); ctx.stroke();
        break;
      }
      case 'cat': {
        ctx.fillStyle = shade(cssColor(role.color), -0.08);
        ctx.beginPath(); ctx.moveTo(-24, -124); ctx.lineTo(-18, -150); ctx.lineTo(-4, -130); ctx.closePath(); ctx.fill();
        ctx.beginPath(); ctx.moveTo(24, -124); ctx.lineTo(18, -150); ctx.lineTo(4, -130); ctx.closePath(); ctx.fill();
        ctx.fillStyle = accent;
        ellipse(ctx, 7, -102, 2, 1.5); ctx.fill();
        break;
      }
      case 'fox': {
        ctx.fillStyle = cssColor(role.color);
        ctx.beginPath(); ctx.moveTo(-24, -124); ctx.lineTo(-20, -154); ctx.lineTo(-2, -130); ctx.closePath(); ctx.fill();
        ctx.beginPath(); ctx.moveTo(24, -124); ctx.lineTo(20, -154); ctx.lineTo(2, -130); ctx.closePath(); ctx.fill();
        ctx.fillStyle = accent;
        ctx.beginPath(); ctx.moveTo(-6, -100); ctx.lineTo(16, -100); ctx.lineTo(5, -92); ctx.closePath(); ctx.fill();
        break;
      }
      case 'panda': {
        ctx.fillStyle = '#2b2f36';
        ellipse(ctx, -18, -134, 9, 9); ctx.fill();
        ellipse(ctx, 18, -134, 9, 9); ctx.fill();
        ellipse(ctx, -10, -114, 7, 9); ctx.fill();
        break;
      }
      case 'tiger': {
        ctx.fillStyle = cssColor(role.color);
        ellipse(ctx, -18, -133, 9, 9); ctx.fill();
        ellipse(ctx, 18, -133, 9, 9); ctx.fill();
        ctx.strokeStyle = '#3b2a1a'; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(-4, -136); ctx.lineTo(-1, -128); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(3, -137); ctx.lineTo(6, -129); ctx.stroke();
        break;
      }
      default: {
        ctx.fillStyle = accent;
        ellipse(ctx, 0, -136, 20, 8); ctx.fill();
      }
    }
    void t;
  }

  /** 怪物：按 shape 画轮廓差异，朝向与勇士相反（面向对手）。 */
  private drawMonster(m: Monster, face: FaceParams, t: number, blink: boolean, flash: number): void {
    const ctx = this.ctx;
    const body = cssColor(m.color);
    const accent = cssColor(m.accent);
    const squash = 1 + Math.sin(t * 1.8) * 0.03;

    ctx.save();
    ctx.scale(1 / squash, squash);

    // 翅膀 / 尖角等背景特征
    if (m.shape === 'winged') {
      ctx.fillStyle = shade(body, -0.25);
      const flap = Math.sin(t * 4) * 0.12;
      ctx.save(); ctx.rotate(flap);
      ctx.beginPath(); ctx.moveTo(-14, -96); ctx.quadraticCurveTo(-64, -140, -52, -62); ctx.quadraticCurveTo(-34, -76, -14, -78); ctx.closePath(); ctx.fill();
      ctx.restore();
      ctx.save(); ctx.rotate(-flap);
      ctx.beginPath(); ctx.moveTo(-2, -96); ctx.quadraticCurveTo(-52, -150, -34, -66); ctx.quadraticCurveTo(-20, -78, -2, -78); ctx.closePath(); ctx.fill();
      ctx.restore();
    }

    // 腿 / 触手
    ctx.fillStyle = shade(body, -0.34);
    roundRect(ctx, -18, -30, 13, 30, 5); ctx.fill();
    roundRect(ctx, 5, -30, 13, 30, 5); ctx.fill();

    // 主体
    const grad = ctx.createLinearGradient(-30, -110, 28, -28);
    grad.addColorStop(0, shade(body, 0.24));
    grad.addColorStop(0.55, body);
    grad.addColorStop(1, shade(body, -0.32));
    ctx.fillStyle = grad;
    const w = m.shape === 'tall' ? 22 : m.shape === 'blob' ? 34 : 28;
    const top = m.shape === 'tall' ? -132 : -112;
    ctx.beginPath();
    ctx.moveTo(-w, -34);
    ctx.quadraticCurveTo(-w - 8, top, 0, top);
    ctx.quadraticCurveTo(w + 8, top, w, -34);
    ctx.closePath();
    ctx.fill();

    // 尖刺
    if (m.shape === 'spike') {
      ctx.fillStyle = accent;
      for (let i = -2; i <= 2; i++) {
        ctx.beginPath();
        ctx.moveTo(i * 12 - 6, -82);
        ctx.lineTo(i * 12, -104 - Math.abs(i) * -4);
        ctx.lineTo(i * 12 + 6, -82);
        ctx.closePath();
        ctx.fill();
      }
    }

    // 角
    if (m.shape === 'horned' || m.shape === 'unicorn') {
      ctx.fillStyle = accent;
      ctx.beginPath(); ctx.moveTo(-20, -108); ctx.lineTo(-30, -140); ctx.lineTo(-8, -118); ctx.closePath(); ctx.fill();
      if (m.shape === 'horned') {
        ctx.beginPath(); ctx.moveTo(18, -108); ctx.lineTo(28, -140); ctx.lineTo(6, -118); ctx.closePath(); ctx.fill();
      } else {
        ctx.beginPath(); ctx.moveTo(-2, -120); ctx.lineTo(-6, -166); ctx.lineTo(8, -122); ctx.closePath(); ctx.fill();
        ctx.fillStyle = shade(body, 0.3);
        for (let i = 0; i < 4; i++) {
          ellipse(ctx, -14 + i * 9, -110 - i * 3, 5, 8); ctx.fill();
        }
      }
    }

    // 肚皮
    ctx.fillStyle = shade(accent, 0.12);
    ellipse(ctx, 0, -62, w * 0.58, 30); ctx.fill();

    // 参数化面部：怪物与勇士共用同一套插值五官（局部 +x 即朝向对手的一侧）
    const eyeTop = m.shape === 'tall' ? -104 : -94;
    this.paintFace(face, {
      nearX: 16, nearY: eyeTop, nearRx: 9, nearRy: 11,
      farX: -5, farY: eyeTop, farRx: 7, farRy: 9,
      mouthX: 5, mouthY: -76, mouthR: 9,
      sweatX: -28, sweatY: eyeTop - 22,
      browY: eyeTop - 12
    }, blink, t, 'monster');

    // 獠牙：受嘴部张开程度影响，张口越大露得越多
    const fangShow = 0.5 + face.mouthOpen * 0.5;
    ctx.fillStyle = '#fff';
    ctx.strokeStyle = '#20263a';
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(-2, -76);
    ctx.lineTo(3, -68 - fangShow * 3);
    ctx.lineTo(6, -76);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    ctx.restore();

    if (flash > 0) {
      ctx.globalAlpha = flash;
      ctx.fillStyle = '#fff';
      ellipse(ctx, 0, -84, 40, 70); ctx.fill();
      ctx.globalAlpha = 1;
    }
  }

  /** 挥砍弧线：2.5D 的夸张动作反馈。 */
  private drawSlash(x: number, y: number, facing: 1 | -1, p: number, kind: Side): void {
    const ctx = this.ctx;
    const alpha = 1 - p;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.translate(x, y);
    ctx.scale(facing, 1);
    ctx.strokeStyle = kind === 'hero' ? '#ffe9a8' : '#ff9b9b';
    ctx.lineWidth = 7 * (1 - p * 0.5);
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.arc(0, 0, 40, -1.0 + p * 1.5, 0.9 + p * 1.5);
    ctx.stroke();
    ctx.strokeStyle = 'rgba(255,255,255,0.85)';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
  }

  private drawHitStars(x: number, y: number, p: number): void {
    const ctx = this.ctx;
    ctx.save();
    ctx.globalAlpha = 1 - p;
    ctx.fillStyle = '#ffe27a';
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2 + p;
      const r = 16 + p * 28;
      const sx = x + Math.cos(a) * r;
      const sy = y + Math.sin(a) * r;
      ctx.beginPath();
      for (let k = 0; k < 8; k++) {
        const ang = (k / 8) * Math.PI * 2;
        const rr = k % 2 === 0 ? 6 : 2.5;
        const px = sx + Math.cos(ang) * rr;
        const py = sy + Math.sin(ang) * rr;
        if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();
  }

  /** 暴击时的整幅暖色闪光，只画一次、随时间快速衰减。 */
  private drawCritFlash(w: number, h: number, now: number): void {
    const crit = this.impacts.some((i) => i.crit && now - i.start < CRIT_IMPACT_MS);
    if (!crit) return;
    const ctx = this.ctx;
    const newest = this.impacts.filter((i) => i.crit).reduce((a, b) => (a.start > b.start ? a : b));
    const p = (now - newest.start) / CRIT_IMPACT_MS;
    const alpha = (1 - p) * 0.22;
    ctx.save();
    const g = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, Math.max(w, h) * 0.7);
    g.addColorStop(0, `rgba(255,236,170,${alpha})`);
    g.addColorStop(1, 'rgba(255,236,170,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
    ctx.restore();
  }

  /**
   * 命中特效层（儿童蜡笔风）：不规则冲击圈 + 放射短擦痕 + 飘散碎屑 + 伤害数字。
   * 全部用折线、不用贝塞尔，与图标/角色贴图同一套画法。
   */
  private drawImpacts(heroX: number, monsterX: number, groundY: number, unit: number, now: number): void {
    const ctx = this.ctx;
    for (const imp of this.impacts) {
      const dur = imp.crit ? CRIT_IMPACT_MS : IMPACT_MS;
      const p = Math.min(1, (now - imp.start) / dur);
      const x = imp.side === 'monster' ? monsterX : heroX;
      const y = groundY - (imp.side === 'monster' ? 84 : 74) * unit;
      const rand = mulberry32(imp.seed);
      const ease = 1 - Math.pow(1 - p, 2.2);
      const fade = 1 - p;
      const ink = imp.crit ? '#c8452f' : CRAYON_INK;
      const fill = imp.crit ? '#ff9b4a' : '#ffd166';

      ctx.save();
      ctx.translate(x, y);
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';

      // 冲击圈：两层抖动的多边形环，外扩 + 变淡
      const rings = imp.crit ? 3 : 2;
      for (let r = 0; r < rings; r++) {
        const base = (18 + r * 14 + ease * (imp.crit ? 78 : 48)) * unit;
        const pts = 9 + r * 2;
        ctx.globalAlpha = fade * (0.9 - r * 0.22);
        ctx.strokeStyle = r % 2 === 0 ? ink : fill;
        ctx.lineWidth = (r % 2 === 0 ? 4.2 : 2.6) * unit * (1 - p * 0.45);
        ctx.beginPath();
        for (let k = 0; k <= pts; k++) {
          const a = (k / pts) * Math.PI * 2 + r * 0.4;
          const wob = 1 + (rand() - 0.5) * 0.34;
          const px = Math.cos(a) * base * wob;
          const py = Math.sin(a) * base * wob * 0.82;
          if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();
      }

      // 放射短擦痕：像蜡笔快速划出的几笔
      const strokes = imp.crit ? 10 : 7;
      ctx.globalAlpha = fade * 0.85;
      ctx.strokeStyle = fill;
      ctx.lineWidth = 3.4 * unit * (1 - p * 0.4);
      for (let i = 0; i < strokes; i++) {
        const a = (i / strokes) * Math.PI * 2 + (rand() - 0.5) * 0.5;
        const r0 = (10 + ease * 34) * unit;
        const r1 = r0 + (10 + rand() * 16 + (imp.crit ? 12 : 0)) * unit;
        const off = (rand() - 0.5) * 6 * unit;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * r0, Math.sin(a) * r0 * 0.85 + off);
        ctx.lineTo(Math.cos(a + 0.12) * (r0 + r1) / 2, Math.sin(a + 0.12) * (r0 + r1) / 2 * 0.85 + off);
        ctx.lineTo(Math.cos(a) * r1, Math.sin(a) * r1 * 0.85 + off);
        ctx.stroke();
      }

      // 飘散碎屑：小三角/短块，向上散开并下落
      const bits = imp.crit ? 12 : 8;
      ctx.strokeStyle = ink;
      ctx.lineWidth = 1.6 * unit;
      for (let i = 0; i < bits; i++) {
        const a = (i / bits) * Math.PI * 2 + rand();
        const speed = 34 + rand() * 46;
        const bx = Math.cos(a) * speed * ease * unit;
        const by = (Math.sin(a) * speed * 0.55 - 26 * ease + 30 * ease * ease) * unit;
        const s = (3 + rand() * 4) * unit * (1 - p * 0.35);
        ctx.globalAlpha = fade * 0.75;
        ctx.fillStyle = i % 3 === 0 ? fill : (i % 3 === 1 ? '#f6e2b3' : '#fff5d9');
        ctx.beginPath();
        ctx.moveTo(bx - s, by);
        ctx.lineTo(bx, by - s * 1.4);
        ctx.lineTo(bx + s, by + s * 0.3);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      }

      // 伤害数字：先上浮再停住，暴击时更大并带「暴击!」
      if (imp.damage > 0) {
        const tp = Math.min(1, p * 1.8);
        const rise = (1 - Math.pow(1 - tp, 2)) * 46 * unit;
        const scale = (imp.crit ? 1.5 : 1.1) * (1 + (1 - tp) * 0.45);
        ctx.globalAlpha = p < 0.72 ? 1 : (1 - p) / 0.28;
        ctx.save();
        ctx.translate(0, -rise - 26 * unit);
        ctx.rotate((rand() - 0.5) * 0.12);
        ctx.scale(scale, scale);
        const label = `${imp.damage}`;
        ctx.font = `800 ${imp.crit ? 34 : 27}px -apple-system, "PingFang SC", sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.lineJoin = 'round';
        ctx.strokeStyle = '#fff8e6';
        ctx.lineWidth = 6;
        ctx.strokeText(label, 0, 0);
        ctx.fillStyle = imp.crit ? '#e0452b' : '#2f6f4f';
        ctx.fillText(label, 0, 0);
        if (imp.crit) {
          ctx.font = `800 15px -apple-system, "PingFang SC", sans-serif`;
          ctx.strokeStyle = '#fff8e6';
          ctx.lineWidth = 5;
          ctx.strokeText('暴击!', 0, -26);
          ctx.fillStyle = '#c8452f';
          ctx.fillText('暴击!', 0, -26);
        }
        ctx.restore();
      }

      ctx.restore();
    }
  }

  /** 前景草叶：快速视差层，强化空间纵深。 */
  private drawForeground(w: number, h: number, t: number): void {
    const ctx = this.ctx;
    ctx.save();
    ctx.fillStyle = '#1c3358';
    ctx.globalAlpha = 0.85;
    const sway = Math.sin(t * 1.3) * 3;
    for (let i = 0; i < 14; i++) {
      const x = (i / 13) * w + Math.sin(i * 2.7) * 12;
      const hh = 14 + (i % 4) * 7;
      ctx.beginPath();
      ctx.moveTo(x - 6, h);
      ctx.quadraticCurveTo(x + sway, h - hh * 0.6, x + 8 + sway, h - hh);
      ctx.quadraticCurveTo(x + 4, h - hh * 0.5, x + 7, h);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();
  }
}
