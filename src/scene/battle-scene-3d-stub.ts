/**
 * 瘦包版（VITE_NO_3D=1）3D 桩模块：接口与 battle-scene-3d.ts 完全一致，
 * 但不含任何 Three.js 代码，three chunk 与 draco 解码器都不会进 bundle。
 *
 * 运行时行为约定（main.ts 依赖）：
 *  - isWebGLAvailable() 返回 false → effectiveRenderMode 恒为 2.5d
 *  - BattleScene.hasModels() 返回 false → 界面判定「无 3D 模型」走 2.5D 分支
 *  - preloadModel / onModelProgress / offModelProgress 为无害空操作
 */
import type { Monster, Role } from '../core/data';
import type { Side } from './battle-scene-2d';

export interface Scene3DStub {
  onModelReady?: (side: Side) => void;
  setHero(role: Role): void;
  setMonster(monster: Monster): void;
  heroAttack(): void;
  monsterAttack(): void;
  hit(side: Side, opts?: { crit?: boolean; damage?: number }): void;
  dispose(): void;
}

export function onModelProgress(_path: string, _callback: (ratio: number) => void): void {}

export function offModelProgress(_path: string, _callback: (ratio: number) => void): void {}

export function isWebGLAvailable(): boolean {
  return false;
}

export function preloadModel(_path: string): void {}

export class BattleScene {
  static hasModels(_role: Role, _monster: Monster): boolean {
    return false;
  }

  // main.ts 只在 NO_3D 下才可能碰到本类，构造即抛错兜底（正常流程不会走到）。
  constructor(_container: HTMLElement) {
    throw new Error('3D scene unavailable in slim build');
  }
}

export type { Side };
