/** 瘦包版桥接实现：re-export 纯桩，three.js 与 draco 完全不进 bundle。 */
export { BattleScene, preloadModel, onModelProgress, offModelProgress, isWebGLAvailable } from './battle-scene-3d-stub';
export type { Side } from './battle-scene-2d';
