/* 英语勇士 Service Worker
 * 策略：页面走网络优先（保证更新），3D 模型 / 音频 / Draco 解码器 / 角色贴图 / 页面背景走缓存优先，
 * 首次访问后离线可玩。
 *
 * 版本号规则：任何 /models/ /audios/ /characters/ /backgrounds/ 下的同名文件内容变了，
 * 必须把 CACHE 版本号 +1。activate 阶段会删掉旧版本缓存，否则老玩家会一直听到/看到旧资源
 * （缓存优先 + ignoreSearch，不会自动失效）。
 *   v2：新增角色贴图与页面背景
 *   v3：听力音频全部换成 edge-tts 神经语音并裁掉两端静音
 *   v4：角色贴图全部重绘为儿童蜡笔风（16 张 /characters/*.png）
 *   v5：角色扩到 32 张（新增 8 勇士 + 8 怪兽的蜡笔立绘）
 *   v6：瘦包——移除 3D 模型与 Draco，整作只用 2.5D 蜡笔立绘
 *   v7：角色贴图抠掉白底（透明底）
 *   v8：题库扩容到 760 题、阅读 30 篇（新增听力音频）
 *   v9：多档案 + 成就徽章（新增 pen/plus/flame/flag 四个蜡笔图标）
 *   v10：题库扩容到 1000 题、阅读 40 篇 + 每日任务系统
 *   v11：学习报告看板（答题趋势 / 打卡日历 / 错题分布）
 *   v12：口语跟读（识别打分 + 录音自评降级）/ 报告导出分享图 / 字号无障碍 / 角色扩到 64 张（28 勇士 + 36 怪兽）
 *   v23：存档备份恢复 / 自然拼读 100 题 / 生词本 / Boss 关 / 家长周报 / 结算战绩图 / 阅读 80 篇 / PWA 安装引导 / iPad 适配
 *   v24：能力雷达图 / 连续打卡隐藏成就
 *   v25：近义词题型 / 错题举一反三 / 家长 PIN 锁 / 报告导出 PDF / 章节地图 / 分级阅读 / 伙伴养成 / 口语逐词热力图 / 代码分包 / 存档版本迁移 / 无障碍增强 / 中英双语界面
 *   v26：自适应出题 / 听力语速 / 阅读判断题 / 每日提醒 / 词缀练习赛 / 听写挑战赛 / 章节仪式 / 性能预算 / CEFR / CSV 报表
 *   v27：十二星座勇士（持武器）+ 十二星座动物怪兽，角色贴图扩至 100 张
 *   v28：UX 优化——行动首页/一键领任务/战斗中断续局/家长专区/音频三通道/新手引导/键盘操作/离线角标/星座成就
 *   v29：百宝箱懒加载分包/存档自动快照/生词间隔重复与快闪测试/每日热身/连续打卡火焰/怪兽图鉴/触觉反馈/阅读朗读/周报未读角标
 */
const CACHE = 'english-warrior-v29';
const RUNTIME_PREFIXES = ['/models/', '/audios/', '/draco/', '/assets/', '/characters/', '/backgrounds/'];

self.addEventListener('install', () => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  const isRuntimeCacheable = RUNTIME_PREFIXES.some((prefix) => url.pathname.startsWith(prefix));

  if (isRuntimeCacheable) {
    event.respondWith((async () => {
      const cached = await caches.match(request, { ignoreSearch: true });
      if (cached) return cached;
      try {
        const response = await fetch(request);
        if (response && response.ok) {
          const cache = await caches.open(CACHE);
          cache.put(request, response.clone());
        }
        return response;
      } catch (error) {
        // 离线且未曾缓存：交给页面层回退
        return Response.error();
      }
    })());
    return;
  }

  event.respondWith((async () => {
    try {
      const response = await fetch(request);
      if (request.destination === 'document') {
        const cache = await caches.open(CACHE);
        cache.put(request, response.clone());
      }
      return response;
    } catch (error) {
      const cached = await caches.match(request, { ignoreSearch: true });
      if (cached) return cached;
      const shell = await caches.match('./', { ignoreSearch: true });
      return shell ?? Response.error();
    }
  })());
});
