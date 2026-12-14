/**
 * 3D 渲染桥接层：把 Three.js 版战斗场景的接口收拢到一个模块。
 *
 * Vite 构建时按 resolve.alias 选择实现：
 *  - 完整版：battle-scene-bridge.full.ts（re-export 真 Three.js 场景）
 *  - 瘦包版：battle-scene-bridge.stub.ts（re-export 纯桩，three.js 不进 bundle）
 *
 * vite.config 里：
 *   resolve: { alias: [{ find: /battle-scene-bridge$/, replacement: <对应实现> }] }
 * main.ts 只 import 本路径，永远不直接 import three 相关模块。
 * 两个实现文件导出同一组符号，TS 类型检查同时覆盖。
 */
export { BattleScene, preloadModel, onModelProgress, offModelProgress, isWebGLAvailable } from './battle-scene-3d';
export type { Side } from './battle-scene-2d';
