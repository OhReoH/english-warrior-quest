import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import type { Monster, Role } from '../core/data';

export type Side = 'hero' | 'monster';

interface AnimationState {
  side: Side;
  elapsed: number;
}

interface AnimationActions {
  idle: THREE.AnimationAction | null;
  attack: THREE.AnimationAction | null;
  hit: THREE.AnimationAction | null;
  mixer: THREE.AnimationMixer | null;
}

// 3/4 侧身：默认模型正面朝 +Z（面向相机），左侧勇士向右转 45°，右侧怪物向左转 45°。
const HERO_FACING = Math.PI / 4;
const MONSTER_FACING = -Math.PI / 4;
const ATTACK_DURATION = 0.42;
const HIT_DURATION = 0.32;
// 解码器来自 public/draco/（three 的 glTF 专用版本）。
// 不能用 three 内置的 DRACO_GLTF_CONFIG：Vite 会把它的 new URL 解析成
// /node_modules/.vite/libs/... 这一不存在的路径，请求回退成 HTML 导致解码失败。
const DRACO_PATH = '/draco/';

/** 跨场景实例共享的模型缓存：重复进入同一关卡不必再次下载与解析。 */
const modelCache = new Map<string, THREE.Object3D>();
const modelRequests = new Map<string, Promise<THREE.Object3D>>();
/** 下载进度订阅：path → 回调集合（字节进度，供界面显示进度条）。 */
const progressListeners = new Map<string, Set<(ratio: number) => void>>();

export function onModelProgress(path: string, callback: (ratio: number) => void): void {
  let set = progressListeners.get(path);
  if (!set) {
    set = new Set();
    progressListeners.set(path, set);
  }
  set.add(callback);
}

export function offModelProgress(path: string, callback: (ratio: number) => void): void {
  progressListeners.get(path)?.delete(callback);
}

/** 设备像素比上限：移动 GPU 压力大，手机 dpr=3 收益极小但代价翻倍。 */
function pixelRatioCap(): number {
  const coarse = window.matchMedia?.('(pointer: coarse)').matches ?? false;
  const small = Math.min(window.innerWidth, window.innerHeight) < 700;
  return coarse || small ? 1.5 : 2;
}

/** WebGL 是否可用：老设备或禁用硬件加速时避免 new WebGLRenderer 抛错导致整页白屏。 */
export function isWebGLAvailable(): boolean {
  try {
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2') ?? canvas.getContext('webgl');
    return gl instanceof WebGLRenderingContext || gl instanceof WebGL2RenderingContext;
  } catch {
    return false;
  }
}

let sharedDraco: DRACOLoader | null = null;
function getLoader(): GLTFLoader {
  if (!sharedDraco) {
    sharedDraco = new DRACOLoader();
    sharedDraco.setDecoderPath(DRACO_PATH);
  }
  const loader = new GLTFLoader();
  loader.setDRACOLoader(sharedDraco);
  return loader;
}

export function preloadModel(path: string): void {
  if (modelCache.has(path) || modelRequests.has(path)) return;
  const request = new Promise<THREE.Object3D>((resolve, reject) => {
    getLoader().load(
      path,
      (gltf) => {
        const model = gltf.scene;
        const box = new THREE.Box3().setFromObject(model);
        const center = box.getCenter(new THREE.Vector3());
        model.position.set(-center.x, -box.min.y, -center.z);
        modelCache.set(path, model);
        modelRequests.delete(path);
        progressListeners.delete(path);
        resolve(model);
      },
      (event) => {
        if (!event.lengthComputable || event.total <= 0) return;
        const ratio = Math.min(1, event.loaded / event.total);
        progressListeners.get(path)?.forEach((cb) => cb(ratio));
      },
      (error) => {
        modelRequests.delete(path);
        reject(error);
      }
    );
  });
  modelRequests.set(path, request);
  request.catch(() => undefined);
}

export class BattleScene {
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene = new THREE.Scene();
  private readonly camera: THREE.PerspectiveCamera;
  private readonly hero = new THREE.Group();
  private readonly monster = new THREE.Group();
  private readonly resizeObserver: ResizeObserver;
  private readonly clock = new THREE.Clock();
  private readonly cachedNodes = new Set<THREE.Object3D>();
  private heroToken = 0;
  private monsterToken = 0;
  private attack: AnimationState | null = null;
  private hitAnim: AnimationState | null = null;
  private frameId = 0;
  private heroScale = 1;
  private monsterScale = 1;
  /** 站位距中心的距离，随画布宽高比动态调整，保证两侧视觉上真正分开。 */
  private standX = 3;
  private readonly heroRing: THREE.Mesh;
  private readonly monsterRing: THREE.Mesh;
  private disposed = false;
  private paused = false;
  /** 模型挂载完成时回调，供界面隐藏加载提示。 */
  onModelReady?: (side: Side) => void;

  /** 英雄/怪物的动画混合器与动作 */
  private heroAnim: AnimationActions = { idle: null, attack: null, hit: null, mixer: null };
  private monsterAnim: AnimationActions = { idle: null, attack: null, hit: null, mixer: null };
  /** 切后台/切到别的 App 时停渲染：省电、不发烫，回到前台自动续上。 */
  private readonly onVisibility = (): void => {
    this.paused = document.visibilityState !== 'visible';
    if (!this.paused) this.clock.getDelta();
  };

  constructor(container: HTMLElement) {
    const width = Math.max(320, container.clientWidth);
    const height = Math.max(240, container.clientHeight);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, pixelRatioCap()));
    this.renderer.setSize(width, height, false);
    this.renderer.domElement.style.width = '100%';
    this.renderer.domElement.style.height = '100%';
    this.renderer.domElement.style.display = 'block';
    container.appendChild(this.renderer.domElement);

    this.scene.background = new THREE.Color(0xe9f3ff);
    this.camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
    this.camera.position.set(0, 3.3, 9.2);
    this.camera.lookAt(0, 1.15, 0);

    this.scene.add(new THREE.HemisphereLight(0xffffff, 0xc7d8ee, 2.1));
    const key = new THREE.DirectionalLight(0xffffff, 1.8);
    key.position.set(3, 6, 5);
    this.scene.add(key);

    const ground = new THREE.Mesh(
      new THREE.CircleGeometry(5.6, 48),
      new THREE.MeshStandardMaterial({ color: 0xd9e8f8, roughness: 1 })
    );
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.02;
    this.scene.add(ground);

    const ringGeometry = new THREE.RingGeometry(0.86, 0.9, 48);
    const ringMaterial = new THREE.MeshBasicMaterial({ color: 0xb9d4f2, side: THREE.DoubleSide });
    this.heroRing = new THREE.Mesh(ringGeometry, ringMaterial);
    this.monsterRing = new THREE.Mesh(ringGeometry, ringMaterial);
    for (const ring of [this.heroRing, this.monsterRing]) {
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 0.01;
      this.scene.add(ring);
    }

    this.scene.add(this.hero, this.monster);
    this.resize(container);

    this.resizeObserver = new ResizeObserver(() => this.resize(container));
    this.resizeObserver.observe(container);
    document.addEventListener('visibilitychange', this.onVisibility);
    this.loop();
  }

  setHero(role: Role): void {
    this.heroScale = 1;
    this.loadModel(`/models/hero-${role.id}.glb`, 'hero', () => this.buildHeroFallback(role));
  }

  setMonster(monster: Monster): void {
    this.monsterScale = monster.scale;
    this.loadModel(`/models/monster-${monster.id}.glb`, 'monster', () => this.buildMonsterFallback(monster));
  }

  /** 该对战组合是否双方都有 3D 模型（没有的角色只能走 2.5D 蜡笔立绘） */
  static hasModels(role: Role, monster: Monster): boolean {
    return role.hasModel && monster.hasModel;
  }

  private loadModel(path: string, side: Side, fallback: () => void): void {
    const group = side === 'hero' ? this.hero : this.monster;
    const animRef = side === 'hero' ? this.heroAnim : this.monsterAnim;
    const token = side === 'hero' ? ++this.heroToken : ++this.monsterToken;
    this.detach(side);
    this.cleanupAnim(side);

    const show = (model: THREE.Object3D): void => {
      if (!this.isCurrent(side, token) || this.disposed) return;
      const clone = model.clone(true);
      this.cachedNodes.add(clone);
      group.add(clone);

      // 从原始模型（未克隆）提取动画并设置 mixer
      this.setupAnimations(model, side);

      this.onModelReady?.(side);
    };
    const cached = modelCache.get(path);
    if (cached) {
      show(cached);
      return;
    }
    const pending = modelRequests.get(path);
    if (pending) {
      pending.then(show).catch(() => {
        if (this.isCurrent(side, token) && !this.disposed) fallback();
      });
      return;
    }
    preloadModel(path);
    const request = modelRequests.get(path);
    if (!request) {
      fallback();
      return;
    }
    request.then(show).catch(() => {
      if (this.isCurrent(side, token) && !this.disposed) fallback();
    });
  }

  private isCurrent(side: Side, token: number): boolean {
    return side === 'hero' ? this.heroToken === token : this.monsterToken === token;
  }

  private buildHeroFallback(role: Role): void {
    const body = new THREE.Mesh(
      new THREE.CylinderGeometry(0.4, 0.5, 1.0, 8),
      new THREE.MeshStandardMaterial({ color: role.color, flatShading: true })
    );
    body.position.y = 0.82;
    this.hero.add(body);

    const head = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.36, 1),
      new THREE.MeshStandardMaterial({ color: 0xffd7b0, flatShading: true })
    );
    head.position.y = 1.52;
    this.hero.add(head);

    const hat = new THREE.Mesh(
      new THREE.ConeGeometry(0.37, 0.58, 8),
      new THREE.MeshStandardMaterial({ color: role.accent, flatShading: true })
    );
    hat.position.y = 2.02;
    this.hero.add(hat);

    const shield = new THREE.Mesh(
      new THREE.CylinderGeometry(0.36, 0.36, 0.08, 16),
      new THREE.MeshStandardMaterial({ color: role.accent, flatShading: true })
    );
    shield.rotation.z = Math.PI / 2;
    shield.position.set(-0.52, 1.02, 0.12);
    this.hero.add(shield);

    const sword = new THREE.Mesh(
      new THREE.BoxGeometry(0.09, 0.86, 0.09),
      new THREE.MeshStandardMaterial({ color: 0xe4ecf5, flatShading: true })
    );
    sword.rotation.z = -0.32;
    sword.position.set(0.58, 1.12, 0.05);
    this.hero.add(sword);

    this.addEyes(this.hero, 0.33, 1.57, 0.12, 0x3d4a5c);
  }

  private buildMonsterFallback(monster: Monster): void {
    const body = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.7, 1),
      new THREE.MeshStandardMaterial({ color: monster.color, flatShading: true })
    );
    body.position.y = 0.95;
    if (monster.shape === 'tall') body.scale.set(0.85, 1.35, 0.85);
    this.monster.add(body);

    this.addEyes(this.monster, 0.35, monster.shape === 'tall' ? 1.18 : 1.05, 0.55, monster.accent);

    if (monster.shape === 'horned' || monster.shape === 'unicorn') {
      for (const offset of [-0.34, 0.34]) {
        const horn = new THREE.Mesh(
          new THREE.ConeGeometry(0.12, 0.5, 6),
          new THREE.MeshStandardMaterial({ color: monster.accent, flatShading: true })
        );
        horn.position.set(offset, 1.72, 0);
        horn.rotation.z = offset < 0 ? 0.3 : -0.3;
        this.monster.add(horn);
      }
    }

    if (monster.shape === 'spike') {
      for (let i = 0; i < 5; i++) {
        const spike = new THREE.Mesh(
          new THREE.ConeGeometry(0.12, 0.36, 5),
          new THREE.MeshStandardMaterial({ color: monster.accent, flatShading: true })
        );
        const angle = (i / 5) * Math.PI * 2;
        spike.position.set(Math.cos(angle) * 0.42, 1.55, Math.sin(angle) * 0.42);
        spike.rotation.z = Math.cos(angle) * 0.4;
        this.monster.add(spike);
      }
    }

    if (monster.shape === 'winged') {
      for (const offset of [-1, 1]) {
        const wing = new THREE.Mesh(
          new THREE.ConeGeometry(0.38, 1.0, 3),
          new THREE.MeshStandardMaterial({ color: monster.accent, flatShading: true, side: THREE.DoubleSide })
        );
        wing.position.set(offset * 0.7, 1.1, -0.25);
        wing.rotation.z = offset * 0.9;
        this.monster.add(wing);
      }
    }
  }

  heroAttack(): void {
    this.attack = { side: 'hero', elapsed: 0 };
    const ref = this.heroAnim;
    if (ref.attack) {
      ref.attack.reset().play();
      if (ref.idle) ref.attack.crossFadeFrom(ref.idle, 0.08, true);
    }
  }

  monsterAttack(): void {
    this.attack = { side: 'monster', elapsed: 0 };
    const ref = this.monsterAnim;
    if (ref.attack) {
      ref.attack.reset().play();
      if (ref.idle) ref.attack.crossFadeFrom(ref.idle, 0.08, true);
    }
  }

  /** 触发受击动画 */
  hit(side: Side): void {
    this.hitAnim = { side, elapsed: 0 };
    const ref = side === 'hero' ? this.heroAnim : this.monsterAnim;
    if (ref.hit) {
      ref.hit.reset().play();
      // 无 idle 片段（静态模型）时不做交叉淡入，否则 crossFadeFrom(null) 抛错
      if (ref.idle) ref.hit.crossFadeFrom(ref.idle, 0.08, true);
    }
  }

  private addEyes(group: THREE.Group, distance: number, y: number, z: number, pupil: number): void {
    for (const offset of [-distance, distance]) {
      const eye = new THREE.Mesh(
        new THREE.SphereGeometry(0.11, 12, 10),
        new THREE.MeshStandardMaterial({ color: 0xffffff })
      );
      eye.position.set(offset, y, z);
      group.add(eye);
      const dot = new THREE.Mesh(
        new THREE.SphereGeometry(0.05, 10, 8),
        new THREE.MeshStandardMaterial({ color: pupil })
      );
      dot.position.set(offset, y, z + 0.09);
      group.add(dot);
    }
  }

  /**
   * 移除模型。来自共享缓存的克隆与缓存共用几何体和材质，只断开挂载；
   * 回退用的程序化网格由本场景创建，需要释放。
   */
  private detach(side: Side): void {
    const group = side === 'hero' ? this.hero : this.monster;
    for (const child of [...group.children]) {
      group.remove(child);
      if (this.cachedNodes.has(child)) {
        this.cachedNodes.delete(child);
        continue;
      }
      child.traverse((node) => {
        if (!(node instanceof THREE.Mesh)) return;
        node.geometry.dispose();
        const material = node.material;
        if (Array.isArray(material)) material.forEach((item) => item.dispose());
        else material.dispose();
      });
    }
  }

  /** 从加载的模型提取并缓存动画片段 */
  private setupAnimations(model: THREE.Object3D, side: Side): void {
    const ref = side === 'hero' ? this.heroAnim : this.monsterAnim;
    if (!model.animations || model.animations.length === 0) return;

    // 创建 mixer（共用模型的动画）
    ref.mixer = new THREE.AnimationMixer(model);

    // 查找三种动画
    const clips = {
      idle: model.animations.find((a) => a.name.includes('idle')),
      attack: model.animations.find((a) => a.name.includes('attack')),
      hit: model.animations.find((a) => a.name.includes('hit')),
    };

    if (clips.idle) {
      ref.idle = ref.mixer.clipAction(clips.idle);
      ref.idle.setLoop(THREE.LoopRepeat, Infinity);
      ref.idle.clampWhenFinished = true;
      ref.idle.play();
    }
    if (clips.attack) {
      ref.attack = ref.mixer.clipAction(clips.attack);
      ref.attack.setLoop(THREE.LoopOnce, 1);
      ref.attack.clampWhenFinished = true;
    }
    if (clips.hit) {
      ref.hit = ref.mixer.clipAction(clips.hit);
      ref.hit.setLoop(THREE.LoopOnce, 1);
      ref.hit.clampWhenFinished = true;
    }
  }

  private cleanupAnim(side: Side): void {
    const ref = side === 'hero' ? this.heroAnim : this.monsterAnim;
    if (ref.mixer) {
      ref.mixer.stopAllAction();
      ref.mixer = null;
    }
    ref.idle = ref.attack = ref.hit = null;
  }

  private resize(container: HTMLElement): void {
    const width = Math.max(320, container.clientWidth);
    const height = Math.max(240, container.clientHeight);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height, false);

    // 按相机在 z=0 平面的横向半宽计算站位，宽屏/窄屏都落在约 1/4 与 3/4 处。
    const halfWidth = this.camera.position.z * Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)) * this.camera.aspect;
    this.standX = Math.min(4.6, halfWidth * 0.55);
    this.heroRing.position.x = -this.standX;
    this.monsterRing.position.x = this.standX;
  }

  private loop = (): void => {
    if (this.disposed) return;
    this.frameId = requestAnimationFrame(this.loop);
    if (this.paused) return; // 页面在后台：不渲染也不推进动画时钟
    const delta = Math.min(this.clock.getDelta(), 0.05);
    const time = this.clock.elapsedTime;

    this.hero.position.y = Math.sin(time * 2.2) * 0.05;
    this.monster.position.y = Math.sin(time * 1.8 + 1) * 0.06;
    // 在 3/4 侧身基准上叠加轻微呼吸摆动，始终面向对手。
    this.hero.rotation.y = HERO_FACING + Math.sin(time * 0.8) * 0.12;
    this.monster.rotation.y = MONSTER_FACING + Math.sin(time * 0.7 + 1) * 0.14;

    this.hero.position.x = -this.standX;
    this.monster.position.x = this.standX;
    this.hero.scale.setScalar(this.heroScale);
    this.monster.scale.setScalar(this.monsterScale);
    this.hero.rotation.z = 0;
    this.monster.rotation.z = 0;

    if (this.attack) {
      this.attack.elapsed += delta;
      const t = Math.min(1, this.attack.elapsed / ATTACK_DURATION);
      const group = this.attack.side === 'hero' ? this.hero : this.monster;
      const base = this.attack.side === 'hero' ? -this.standX : this.standX;
      const direction = this.attack.side === 'hero' ? 1 : -1;
      group.position.x = base + direction * Math.sin(Math.PI * t) * 0.85;
      if (t >= 1) this.attack = null;
    }

    if (this.hitAnim) {
      this.hitAnim.elapsed += delta;
      const t = Math.min(1, this.hitAnim.elapsed / HIT_DURATION);
      const group = this.hitAnim.side === 'hero' ? this.hero : this.monster;
      const scale = this.hitAnim.side === 'hero' ? this.heroScale : this.monsterScale;
      group.scale.setScalar(scale * (1 + Math.sin(Math.PI * t) * 0.14));
      group.rotation.z = Math.sin(t * Math.PI * 4) * 0.08;
      if (t >= 1) this.hitAnim = null;
    }

    // 更新骨骼动画混合器
    if (this.heroAnim.mixer) this.heroAnim.mixer.update(delta);
    if (this.monsterAnim.mixer) this.monsterAnim.mixer.update(delta);

    this.renderer.render(this.scene, this.camera);
  };

  dispose(): void {
    this.disposed = true;
    cancelAnimationFrame(this.frameId);
    document.removeEventListener('visibilitychange', this.onVisibility);
    this.resizeObserver.disconnect();
    this.detach('hero');
    this.detach('monster');
    this.cleanupAnim('hero');
    this.cleanupAnim('monster');
    this.onModelReady = undefined;
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }
}
