/**
 * main.ts 与懒加载模块（toolbox-tools 等）共用的基础工具。
 * 独立成文件以便动态 import 的模块复用，而无需把主 chunk 拖进依赖图。
 */

/** HTML 转义：拼模板字符串前对所有动态文本使用。 */
export function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (char) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[char] ?? char);
}

/** Web Speech 识别的最小类型描述（Chrome/Safari 前缀实现共用）。 */
export interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  start(): void;
  stop(): void;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
}

let toastTimer = 0;

/** 顶部 toast 提示（1.8s 自动消失）。 */
export function toast(message: string): void {
  const node = document.querySelector<HTMLElement>('#toast');
  if (!node) return;
  node.textContent = message;
  node.classList.add('visible');
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => node.classList.remove('visible'), 1800);
}
