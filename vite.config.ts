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
    rollupOptions: no3d
      ? {}
      : {
          output: {
            // three 单独成包：业务代码改动时不必重新下载引擎。
            // 不单独拆 loaders——DRACOLoader 内联的解码器资源会随引用打包，
            // 拆包反而造成 wasm 出现两份副本。
            manualChunks: { three: ['three'] },
          },
        },
  },
});
