const BGM_VOLUME = 0.35;
const DUCK_VOLUME = 0.08;
const SFX_VOLUME = 0.5;

/** WebAudio 程序化音效：不依赖任何音频素材，振荡器现场合成。 */
interface SfxTone {
  freq: number;
  type?: OscillatorType;
  /** 相对发声起点的秒数 */
  at?: number;
  /** 时长（秒） */
  dur?: number;
  /** 相对音量（0–1） */
  gain?: number;
  /** 频率滑向目标（Hz），做滑音 */
  slideTo?: number;
}

export class GameAudio {
  private readonly bgm = new Audio('/audios/bgm.m4a');
  private question: HTMLAudioElement | null = null;
  private enabled = true;
  private unlocked = false;
  private ctx: AudioContext | null = null;

  constructor() {
    this.bgm.loop = true;
    this.bgm.preload = 'auto';
    this.bgm.volume = BGM_VOLUME;
  }

  unlock(): void {
    if (this.unlocked) return;
    this.unlocked = true;
    if (this.enabled) void this.bgm.play().catch(() => undefined);
  }

  /** 懒建 AudioContext（首次用户手势时才有权限），失败后不再重试。 */
  private audioContext(): AudioContext | null {
    if (!this.ctx) {
      try {
        const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
        if (!Ctor) return null;
        this.ctx = new Ctor();
      } catch {
        return null;
      }
    }
    if (this.ctx.state === 'suspended') void this.ctx.resume().catch(() => undefined);
    return this.ctx;
  }

  /** 合成一组音：每个 SfxTone 起一个振荡器 + 指数衰减包络。 */
  private tones(list: SfxTone[]): void {
    if (!this.enabled) return;
    const ctx = this.audioContext();
    if (!ctx) return;
    const t0 = ctx.currentTime;
    // 音效期间压低 BGM，播完自动恢复
    this.bgm.volume = DUCK_VOLUME;
    let longest = 0;
    for (const tone of list) {
      const at = t0 + (tone.at ?? 0);
      const dur = tone.dur ?? 0.18;
      longest = Math.max(longest, (tone.at ?? 0) + dur);
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = tone.type ?? 'sine';
      osc.frequency.setValueAtTime(tone.freq, at);
      if (tone.slideTo) osc.frequency.exponentialRampToValueAtTime(Math.max(1, tone.slideTo), at + dur);
      const peak = (tone.gain ?? 1) * SFX_VOLUME;
      gain.gain.setValueAtTime(0.0001, at);
      gain.gain.exponentialRampToValueAtTime(peak, at + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.0001, at + dur);
      osc.connect(gain).connect(ctx.destination);
      osc.start(at);
      osc.stop(at + dur + 0.05);
    }
    window.setTimeout(() => this.endDuck(), longest * 1000);
  }

  /** 答对：上行双音「叮-咚」 */
  playCorrect(): void {
    this.tones([
      { freq: 660, type: 'triangle', dur: 0.12 },
      { freq: 880, type: 'triangle', at: 0.09, dur: 0.2 },
    ]);
  }

  /** 暴击：三上行琶音 + 高音铃 */
  playCrit(): void {
    this.tones([
      { freq: 523, type: 'triangle', dur: 0.1 },
      { freq: 659, type: 'triangle', at: 0.07, dur: 0.1 },
      { freq: 784, type: 'triangle', at: 0.14, dur: 0.16 },
      { freq: 1175, type: 'sine', at: 0.2, dur: 0.35, gain: 0.6 },
    ]);
  }

  /** 答错：低频短「嗡」下坠 */
  playWrong(): void {
    this.tones([
      { freq: 220, type: 'square', gain: 0.45, dur: 0.22, slideTo: 120 },
    ]);
  }

  /** 胜利：五音上行小琶音 */
  playVictory(): void {
    this.tones([
      { freq: 523, type: 'triangle', dur: 0.14 },
      { freq: 659, type: 'triangle', at: 0.12, dur: 0.14 },
      { freq: 784, type: 'triangle', at: 0.24, dur: 0.14 },
      { freq: 1047, type: 'triangle', at: 0.36, dur: 0.4 },
    ]);
  }

  /** 失败：三音下行 */
  playDefeat(): void {
    this.tones([
      { freq: 440, type: 'triangle', dur: 0.18 },
      { freq: 349, type: 'triangle', at: 0.16, dur: 0.18 },
      { freq: 262, type: 'triangle', at: 0.32, dur: 0.45 },
    ]);
  }

  setEnabled(enabled: boolean): void {
    this.enabled = enabled;
    this.bgm.volume = enabled ? BGM_VOLUME : 0;
    if (!enabled) this.stopQuestion();
    else if (this.unlocked) void this.bgm.play().catch(() => undefined);
  }

  playQuestion(src: string): void {
    if (!this.enabled || !src) return;
    this.stopQuestion();
    const audio = new Audio(src);
    this.question = audio;
    audio.onended = () => this.endDuck();
    audio.onerror = () => this.endDuck();
    void audio.play()
      .then(() => { this.bgm.volume = DUCK_VOLUME; })
      .catch(() => this.endDuck());
  }

  stopQuestion(): void {
    if (this.question) {
      this.question.onended = null;
      this.question.onerror = null;
      this.question.pause();
      this.question = null;
    }
    this.endDuck();
  }

  private endDuck(): void {
    this.bgm.volume = this.enabled ? BGM_VOLUME : 0;
  }

  vibrate(enabled: boolean): void {
    if (enabled && 'vibrate' in navigator) navigator.vibrate(35);
  }
}
