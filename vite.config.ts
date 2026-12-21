import path from 'node:path';
import { defineConfig } from 'vite';

/** VITE_NO_3D=1 → 瘦包：3D 场景用纯桩模块，three.js 与 draco 完全不进 bundle。 */
const no3d = process.env.VITE_NO_3D === '1';

export default defineConfig({
  resolve: {
    alias: [
      {
        // find 要带路径前缀，且 replacement 必须是绝对路径（不能拼相对段）
        find: /^.*battle-scene-bridge$/,
        replacement: path.resolve(
          'src/scene',
          no3d ? 'battle-scene-bridge.stub.ts' : 'battle-scene-bridge.full.ts'
        ),
      },
    ],
  },
  build: {
    target: 'es2020',
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        // 瘦包：把体积大且稳定的模块拆成独立 chunk，浏览器并行下载、长期缓存，
        // 业务代码改动时无需重下图标与场景引擎。shareCard 已改为动态 import。
        // 完整版：three 单独成包（不拆 loaders，避免 wasm 双份）。
        manualChunks: no3d
          ? {
              icons: ['src/icons.ts'],
              scene2d: ['src/scene/battle-scene-2d.ts']
            }
          : { three: ['three'] },
      },
    },
  },
});
