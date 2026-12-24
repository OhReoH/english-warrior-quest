const BGM_VOLUME = 0.35;
/** 闯关时的背景音量（约为首页的 1/3，不喧宾夺主） */
const BGM_BATTLE_VOLUME = 0.12;
/** 题目/选项音频播放期间背景音增益：0 = 完全关闭 */
const BGM_VOICE_VOLUME = 0;
const SFX_VOLUME = 0.5;

/**
 * BGM 音量状态：
 * - 首页/其它页：BGM_VOLUME
 * - 战斗页：BGM_BATTLE_VOLUME（自动降低）
 * - 题目或选项音频播放中：BGM_VOICE_VOLUME（关闭）
 * 用户总开关关闭时直接 pause()。
 *
 * iOS Safari 中 HTMLMediaElement.volume 是只读属性，设 0 不会静音，
 * 因此分级音量统一通过 Web Audio 的 GainNode 控制。
 */
type BgmLevel = 'normal' | 'battle' | 'voice';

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
  /** 三个独立音频通道：背景音乐 / 答题音效 / 题目朗读 */
  private musicEnabled = true;
  private sfxEnabled = true;
  private ttsEnabled = true;
  private unlocked = false;
  private ctx: AudioContext | null = null;
  /** BGM 经此增益节点输出；建立失败时为 null，降级到 volume 属性 */
  private bgmGain: GainNode | null = null;
  /** 是否正在战斗页（含阅读挑战），决定基础音量档 */
  private inBattle = false;
  /** 听力语速档位：0.8 慢速 / 1 正常 / 1.2 快速 */
  private rate: number = 1;

  constructor() {
    this.bgm.loop = true;
    this.bgm.preload = 'auto';
    this.bgm.volume = BGM_VOLUME;
  }

  unlock(): void {
    if (this.unlocked) return;
    this.unlocked = true;
    // 必须在用户手势内建立音频图，否则 iOS 上 AudioContext 处于 suspended
    this.connectBgm();
    if (this.musicEnabled) void this.bgm.play().catch(() => undefined);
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

  /**
   * 把 BGM 接到 Web Audio 的增益节点，使音量在 iOS 上也可控。
   * 一个 HTMLMediaElement 只能 createMediaElementSource 一次，故加保护。
   */
  private connectBgm(): void {
    if (this.bgmGain) return;
    const ctx = this.audioContext();
    if (!ctx) return;
    try {
      const source = ctx.createMediaElementSource(this.bgm);
      const gain = ctx.createGain();
      gain.gain.value = this.musicEnabled ? BGM_VOLUME : 0;
      source.connect(gain).connect(ctx.destination);
      this.bgmGain = gain;
    } catch {
      // 某些环境不支持 MediaElementSource：降级到 volume 属性（桌面可用）
      this.bgmGain = null;
    }
  }

  /** 应用当前 BGM 音量：优先走 GainNode，降级时用 volume。 */
  private applyBgmLevel(level: BgmLevel): void {
    const target = level === 'voice' ? BGM_VOICE_VOLUME
      : level === 'battle' ? BGM_BATTLE_VOLUME
      : BGM_VOLUME;
    if (this.bgmGain && this.ctx) {
      this.bgmGain.gain.setTargetAtTime(target, this.ctx.currentTime, 0.02);
    } else {
      this.bgm.volume = target;
    }
  }

  /** 当前应有的 BGM 档位：语音播放中优先，其次战斗档。 */
  private currentLevel(): BgmLevel {
    if (this.question) return 'voice';
    return this.inBattle ? 'battle' : 'normal';
  }

  /** 进入/离开战斗页：自动降低或恢复背景音量。 */
  setBattle(active: boolean): void {
    if (this.inBattle === active) return;
    this.inBattle = active;
    if (this.musicEnabled) this.applyBgmLevel(this.currentLevel());
  }

  /** 合成一组音：每个 SfxTone 起一个振荡器 + 指数衰减包络。 */
  private tones(list: SfxTone[]): void {
    if (!this.sfxEnabled) return;
    const ctx = this.audioContext();
    if (!ctx) return;
    const t0 = ctx.currentTime;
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
    void longest;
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

  /** 背景音乐开关：关闭时真正 pause()（iOS 上 volume 只读，必须 pause 才能静音）。 */
  setMusicEnabled(enabled: boolean): void {
    this.musicEnabled = enabled;
    if (!enabled) {
      this.bgm.pause();
      if (this.bgmGain && this.ctx) this.bgmGain.gain.value = 0;
    } else {
      this.applyBgmLevel(this.currentLevel());
      if (this.unlocked) void this.bgm.play().catch(() => undefined);
    }
  }

  /** 答题音效开关：只影响程序化合成的正确/错误/胜负音。 */
  setSfxEnabled(enabled: boolean): void {
    this.sfxEnabled = enabled;
  }

  /** 题目朗读开关：关闭时停掉正在播放的听力音频并不再播放新的。 */
  setTtsEnabled(enabled: boolean): void {
    this.ttsEnabled = enabled;
    if (!enabled) this.stopQuestion();
  }

  /** 旧版总开关：一次性设置全部三个通道（存档迁移/测试兜底用）。 */
  setEnabled(enabled: boolean): void {
    this.setMusicEnabled(enabled);
    this.setSfxEnabled(enabled);
    this.setTtsEnabled(enabled);
  }

  /** 设置听力语速档位（0.8/1/1.2），对正在播的题目即时生效。 */
  setRate(rate: number): void {
    const clamped = Math.min(1.2, Math.max(0.8, rate));
    this.rate = clamped;
    if (this.question) this.question.playbackRate = clamped;
  }

  /** 题目/选项音频播放：期间背景音增益归零，播完按当前档位恢复。 */
  playQuestion(src: string): void {
    if (!this.ttsEnabled || !src) return;
    this.stopQuestion();
    const audio = new Audio(src);
    audio.playbackRate = this.rate;
    this.question = audio;
    const finish = () => {
      if (this.question === audio) this.question = null;
      if (this.musicEnabled) this.applyBgmLevel(this.currentLevel());
    };
    audio.onended = finish;
    audio.onerror = finish;
    // 播放失败也要恢复音量，否则背景音会一直静音
    void audio.play().catch(finish);
    // 立即静音：题目/选项音频播放期间背景音关闭
    this.applyBgmLevel('voice');
  }

  stopQuestion(): void {
    if (this.question) {
      this.question.onended = null;
      this.question.onerror = null;
      this.question.pause();
      this.question = null;
    }
    if (this.musicEnabled) this.applyBgmLevel(this.currentLevel());
  }

  vibrate(enabled: boolean): void {
    if (enabled && 'vibrate' in navigator) navigator.vibrate(35);
  }
}
