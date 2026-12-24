/**
 * 百宝箱工具集（懒加载模块）。
 * main.ts 点击百宝箱卡片时通过 import() 动态加载，主 chunk 不含本文件代码。
 * openToolboxEntry 注入主界面上下文：app 容器 / 音频单例 / 当前进度 / 导航与提示回调。
 */
import { escapeHtml, toast, type SpeechRecognitionLike } from './shared';
import { icon, type IconName } from './icons';
import { BANK, type Question } from './core/questions';
import { reportSummary } from './core/report';
import { scoreSpeech } from './core/speaking';
import {
  AFFIXES, buildLevelQuestions, buildTenseQuiz, buildThemeAtlas, CONVERSION_GROUPS,
  convertUnit, DIALOGUES, estimateVocab, formatConverted, IRREGULAR_VERBS, NUMBER_TABLE, NUMBER_TIPS,
  ORAL_PHRASES, TIME_GROUPS, TIME_TIPS, UNIT_GROUPS, VOCAB_LEVELS, VOCAB_PASS_MIN,
  VOCAB_QUESTIONS_PER_LEVEL, type TenseQuestion, type VocabQuestion
} from './core/toolbox';
import { buildAffixQuiz } from './core/affixQuiz';
import { buildDictationRound, checkDictation, dictationAudio, dictationVerdict, type DictationWord } from './core/dictation';
import { saveProgress, type Progress } from './core/store';
import {
  findBankQuestion, recordDailyAnswer, recordReviewCorrect, recordWrong, reviewDue,
  reviewStats, streakDays, type ReviewEntry
} from './core/review';
import { listWords, removeWord, clearWordBook, MAX_WORDS, wordDue, recordWordCorrect, recordWordWrong } from './core/wordbook';
import { buildWordQuiz, wordQuizVerdict } from './core/wordquiz';
import type { GameAudio } from './audio';

/** 主界面注入的上下文。 */
export interface ToolboxCtx {
  app: HTMLElement;
  audio: GameAudio;
  progress: Progress;
  toolboxShell: (title: string, body: string) => void;
  bindNav: () => void;
  backToToolbox: () => void;
  syncAchievements: () => void;
}

let app: HTMLElement;
let audio: GameAudio;
let progress: Progress;
let toolboxShellFn: (title: string, body: string) => void;
let bindNavFn: () => void;
let backToToolboxFn: () => void;
let syncAchievementsFn: () => void;

// 与 main.ts 同名的 shim：块内代码零改写迁移
function toolboxShell(title: string, body: string): void { toolboxShellFn(title, body); }
function bindNav(): void { bindNavFn(); }
function renderToolbox(): void { backToToolboxFn(); }
function syncAchievements(): void { syncAchievementsFn(); }

/** 入口：main.ts 动态 import 本模块后调用。 */
export function openToolboxEntry(id: string, ctx: ToolboxCtx): void {
  app = ctx.app;
  audio = ctx.audio;
  progress = ctx.progress;
  toolboxShellFn = ctx.toolboxShell;
  bindNavFn = ctx.bindNav;
  backToToolboxFn = ctx.backToToolbox;
  syncAchievementsFn = ctx.syncAchievements;
  if (id === 'vocab') startVocabTest();
  else if (id === 'units') renderUnitsTool();
  else if (id === 'numbers') renderNumbersTool();
  else if (id === 'verbs') renderVerbsTool();
  else if (id === 'tense') startTenseTrainer();
  else if (id === 'time') renderTimeTool();
  else if (id === 'phrases') renderPhrasesTool();
  else if (id === 'slangdict') renderSlangDict();
  else if (id === 'flashcards') startFlashcards();
  else if (id === 'dialogue') renderDialogues();
  else if (id === 'converter') renderConverter();
  else if (id === 'themes') renderThemes();
  else if (id === 'affixes') renderAffixes();
  else if (id === 'affixquiz') startAffixQuiz();
  else if (id === 'dictation') startDictation();
  else if (id === 'milestones') renderMilestones();
  else if (id === 'wordbook') renderWordBook();
  else if (id === 'wordquiz') startWordQuiz();
  else renderToolbox();
}

/** 词汇量测试：逐级抽样，答对 4/5 进下一级；中途可在任意一步结束拿到估算值。 */
function startVocabTest(): void {
  let levelIndex = 0;
  let questions: VocabQuestion[] = [];
  let index = 0;
  let correct = 0;
  let answered = 0;

  const renderQuestion = (): void => {
    if (index >= questions.length) {
      const passed = correct >= VOCAB_PASS_MIN;
      if (passed && levelIndex + 1 < VOCAB_LEVELS.length) {
        levelIndex += 1;
        questions = buildLevelQuestions(levelIndex);
        index = 0;
        correct = 0;
        toolboxShell('词汇量测试', `
          <div class="result-banner">「${escapeHtml(VOCAB_LEVELS[levelIndex - 1].name)}」通过！进入「${escapeHtml(VOCAB_LEVELS[levelIndex].name)}」</div>
          <div id="vocab-body"></div>`);
        renderQuestion();
        return;
      }
      const estimate = estimateVocab(passed ? levelIndex + 1 : levelIndex, passed ? 0 : correct);
      const totalAnswered = answered;
      // 走完测试阶梯即记录「词汇新星」成就候选
      progress.vocabDone = true;
      saveProgress(progress);
      syncAchievements();
      toolboxShell('词汇量测试 · 结果', `
        <div class="result-banner"><strong>${escapeHtml(estimate.verdict)}</strong><br>
          估算词汇量约 <strong>${estimate.estimate}</strong> 词（测试 ${totalAnswered} 题，走到「${escapeHtml(VOCAB_LEVELS[levelIndex].name)}」）<br>
          <span class="muted">估算仅供参考，不是证书；词汇量 = 认识 + 会用，闯关答题本身也在涨。</span></div>
        <div class="actions">
          <button class="btn primary" id="vocab-retry">${icon('magnifier', 20, 'btn-ic')}再测一次</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      bindNav();
      document.querySelector('#vocab-retry')?.addEventListener('click', startVocabTest);
      return;
    }
    const q = questions[index];
    const body = document.querySelector<HTMLElement>('#vocab-body');
    if (!body) return;
    body.innerHTML = `
      <p class="muted">第 ${levelIndex + 1} 级「${escapeHtml(VOCAB_LEVELS[levelIndex].name)}」 · 第 ${index + 1}/${questions.length} 题 · 已答对 ${correct}</p>
      <p class="question-label"><strong>${escapeHtml(q.word)}</strong> 是什么意思？</p>
      <div class="options">
        ${q.options.map((option, i) => `<button class="option" data-vocab-answer="${i}">${escapeHtml(option)}</button>`).join('')}
      </div>
      <div class="actions"><button class="btn small" id="vocab-stop">结束测试</button></div>`;
    body.querySelectorAll<HTMLButtonElement>('[data-vocab-answer]').forEach((button) => {
      button.addEventListener('click', () => {
        if (Number(button.dataset.vocabAnswer) === q.answer) correct += 1;
        answered += 1;
        index += 1;
        renderQuestion();
      });
    });
    document.querySelector('#vocab-stop')?.addEventListener('click', () => {
      const estimate = estimateVocab(levelIndex, correct);
      // 提前结束：至少完整答完一级（5 题）才算完成过一次测试
      if (answered >= VOCAB_QUESTIONS_PER_LEVEL) {
        progress.vocabDone = true;
        saveProgress(progress);
        syncAchievements();
      }
      toolboxShell('词汇量测试 · 结果', `
        <div class="result-banner">测试提前结束。<br>
          估算词汇量约 <strong>${estimate.estimate}</strong> 词（测试 ${answered} 题，停在「${escapeHtml(VOCAB_LEVELS[levelIndex].name)}」）<br>
          <span class="muted">${escapeHtml(estimate.verdict)}</span></div>
        <div class="actions">
          <button class="btn primary" id="vocab-retry">${icon('magnifier', 20, 'btn-ic')}再测一次</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      bindNav();
      document.querySelector('#vocab-retry')?.addEventListener('click', startVocabTest);
    });
  };

  questions = buildLevelQuestions(0);
  toolboxShell('词汇量测试', `
    <p class="muted">共 ${VOCAB_LEVELS.length} 级，每级 5 题：${VOCAB_LEVELS.map((lv) => lv.name).join(' → ')}。每级答对 ${VOCAB_PASS_MIN} 题就进入下一级。</p>
    <div id="vocab-body"></div>`);
  renderQuestion();
}

function renderUnitsTool(): void {
  toolboxShell('单位中英文对照', `
    <p class="muted">美国、英国日常用的单位和中国公制单位的对照与换算。</p>
    ${UNIT_GROUPS.map((group) => `
      <section class="card">
        <h2>${escapeHtml(group.group)}</h2>
        <table class="toolbox-table">
          <thead><tr><th>英文</th><th>中文</th><th>换算 / 说明</th></tr></thead>
          <tbody>
            ${group.rows.map((row) => `<tr><td><strong>${escapeHtml(row[0])}</strong></td><td>${escapeHtml(row[1])}</td><td>${escapeHtml(row[2])}</td></tr>`).join('')}
          </tbody>
        </table>
      </section>`).join('')}`);
}

function renderNumbersTool(): void {
  toolboxShell('数字读法表', `
    <section class="card">
      <div class="number-grid">
        ${NUMBER_TABLE.map((row) => `<span class="number-chip"><strong>${escapeHtml(row[0])}</strong> ${escapeHtml(row[1])}</span>`).join('')}
      </div>
    </section>
    <section class="card">
      <h2>读数小窍门</h2>
      <ul class="tip-list">${NUMBER_TIPS.map((tip) => `<li>${escapeHtml(tip)}</li>`).join('')}</ul>
    </section>`);
}

function renderVerbsTool(): void {
  toolboxShell('不规则动词表', `
    <p class="muted">一般过去时与现在完成时都要用到的动词三态表。</p>
    <section class="card">
      <table class="toolbox-table">
        <thead><tr><th>原形</th><th>过去式</th><th>过去分词</th><th>意思</th></tr></thead>
        <tbody>
          ${IRREGULAR_VERBS.map((row) => `<tr><td><strong>${escapeHtml(row[0])}</strong></td><td>${escapeHtml(row[1])}</td><td>${escapeHtml(row[2])}</td><td>${escapeHtml(row[3])}</td></tr>`).join('')}
        </tbody>
      </table>
    </section>`);
}

/** 用浏览器内置语音朗读英文词条，免费且无需音频文件；用户点击才触发。 */
function speakEnglish(text: string): void {
  if (!('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = 'en-US';
  utterance.rate = 0.85;
  window.speechSynthesis.speak(utterance);
}

/** 时态转换器：五类时态各抽 2 题，选完立刻看提示，错题不影响闯关进度。 */
function startTenseTrainer(): void {
  const quiz: TenseQuestion[] = buildTenseQuiz();
  let index = 0;
  let correct = 0;

  const render = (): void => {
    if (index >= quiz.length) {
      toolboxShell('时态转换器 · 结果', `
        <div class="result-banner"><strong>完成 ${quiz.length} 题，答对 ${correct} 题。</strong><br>
          <span class="muted">${correct >= 8
            ? '时态掌握得很稳，去第 25 关后试试综合挑战。'
            : '错题看提示再练一轮，留意句尾的 now / yesterday / tomorrow / already。'}</span></div>
        <div class="actions">
          <button class="btn primary" id="tense-retry">${icon('bolt', 20, 'btn-ic')}再练一轮</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      document.querySelector('#tense-retry')?.addEventListener('click', startTenseTrainer);
      return;
    }

    const q = quiz[index];
    toolboxShell('时态转换器', `
      <p class="muted">五类时态各抽 2 题，共 ${quiz.length} 题。先自己想，再点选项。</p>
      <p class="muted">第 ${index + 1}/${quiz.length} 题 · 答对 ${correct} · <span class="tense-chip">${escapeHtml(q.tense)}</span></p>
      <p class="question-label"><strong>${escapeHtml(q.prompt)}</strong></p>
      <div class="options">
        ${q.options.map((option, i) => `<button class="option" data-tense-answer="${i}">${escapeHtml(option)}</button>`).join('')}
      </div>
      <div id="tense-feedback"></div>`);

    app.querySelectorAll<HTMLButtonElement>('[data-tense-answer]').forEach((button) => {
      button.addEventListener('click', () => {
        const picked = Number(button.dataset.tenseAnswer);
        const ok = picked === q.answer;
        if (ok) correct += 1;
        const feedback = document.querySelector<HTMLElement>('#tense-feedback');
        if (!feedback) return;
        feedback.innerHTML = `
          <div class="tense-feedback ${ok ? 'ok' : 'bad'}">
            <strong>${ok ? '答对了！' : `答错了，正确答案是 ${escapeHtml(q.options[q.answer])}`}</strong>
            <span>${escapeHtml(q.hint)}</span>
          </div>
          <div class="actions"><button class="btn small" id="tense-next">${index + 1 >= quiz.length ? '看结果' : '下一题'}</button></div>`;
        app.querySelectorAll<HTMLButtonElement>('[data-tense-answer]').forEach((b) => { b.disabled = true; });
        document.querySelector('#tense-next')?.addEventListener('click', () => {
          index += 1;
          render();
        });
      });
    });
  };

  render();
}

/** 时间表达表：静态查询 + 点击朗读，数据来自 toolbox.json。 */
function renderTimeTool(): void {
  toolboxShell('时间表达表', `
    <p class="muted">钟点、星期、月份、季节和日期的英文说法。点小喇叭可以听发音。</p>
    ${TIME_GROUPS.map((group) => `
      <section class="card">
        <h2>${escapeHtml(group.group)}</h2>
        <table class="toolbox-table">
          <thead><tr><th>英文</th><th>中文</th><th>读法 / 用法</th><th>听</th></tr></thead>
          <tbody>
            ${group.rows.map((row) => `
              <tr>
                <td><strong>${escapeHtml(row[0])}</strong></td>
                <td>${escapeHtml(row[1])}</td>
                <td>${escapeHtml(row[2])}</td>
                <td><button class="time-speak" data-speak="${escapeHtml(row[0])}" aria-label="朗读 ${escapeHtml(row[0])}">${icon('speaker', 15)}</button></td>
              </tr>`).join('')}
          </tbody>
        </table>
      </section>`).join('')}
    <section class="card">
      <h2>时间小窍门</h2>
      <ul class="tip-list">${TIME_TIPS.map((tip) => `<li>${escapeHtml(tip)}</li>`).join('')}</ul>
    </section>`);

  app.querySelectorAll<HTMLButtonElement>('[data-speak]').forEach((button) => {
    button.addEventListener('click', () => speakEnglish(button.dataset.speak ?? ''));
  });
}

function renderPhrasesTool(): void {
  toolboxShell('常用口语短句', `
    <p class="muted">母语者日常高频说法，学会立刻能用。</p>
    <div class="phrase-list">
      ${ORAL_PHRASES.map((row) => `
        <section class="card phrase-card">
          <strong>${escapeHtml(row[0])}</strong>
          <span>${escapeHtml(row[1])}</span>
          <span class="muted">${escapeHtml(row[2])}</span>
        </section>`).join('')}
    </div>`);
}

/** 俚语词典：直接读题库里的 slang 题，按学习顺序列原文 + 中文 + 提示。 */
function renderSlangDict(): void {
  const slang = BANK.slang ?? [];
  toolboxShell('俚语小词典', `
    <p class="muted">闯关「俚语小达人」和综合关卡出现过的俚语都在这里，共 ${slang.length} 条。</p>
    <div class="phrase-list">
      ${slang.map((q) => `
        <section class="card phrase-card">
          <strong>${escapeHtml(q.prompt.replace(' 是什么意思？', ''))}</strong>
          <span>${escapeHtml(q.options[q.answer])}</span>
          <span class="muted">${escapeHtml(q.hint)}</span>
        </section>`).join('')}
    </div>`);
}

/** 错题闪卡：到期错题逐张翻面，答对推进 1-3-7 天间隔，答错退回第一档。 */
function startFlashcards(): void {
  const due = reviewDue(progress);
  if (!due.length) {
    toolboxShell('错题闪卡复习', `
      <div class="result-banner">现在没有到期的错题卡。<br>
        <span class="muted">闯关答错的题会按 1 天 → 3 天 → 7 天的间隔排期，到期后就能在这里翻卡复习。</span></div>
      <div class="actions"><button class="btn" data-nav="toolbox">回百宝箱</button></div>`);
    return;
  }
  let index = 0;
  let passed = 0;
  const cards = due
    .map((entry) => ({ entry, question: findBankQuestion(entry.id) }))
    .filter((item): item is { entry: ReviewEntry; question: Question } => Boolean(item.question));

  const render = (): void => {
    if (!cards.length) {
      toolboxShell('错题闪卡复习', '<div class="result-banner">错题记录已失效，请回错题本刷新。</div>');
      return;
    }
    if (index >= cards.length) {
      toolboxShell('错题闪卡复习 · 完成', `
        <div class="result-banner"><strong>翻完 ${cards.length} 张卡，答对 ${passed} 张。</strong><br>
          <span class="muted">答对的卡会进入下一档间隔，答错的明天再见。和错题本共用同一份排期。</span></div>
        <div class="actions">
          <button class="btn primary" id="flashcard-retry">${icon('shield', 20, 'btn-ic')}再翻一轮</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      document.querySelector('#flashcard-retry')?.addEventListener('click', startFlashcards);
      return;
    }
    const { entry, question } = cards[index];
    toolboxShell('错题闪卡复习', `
      <p class="muted">第 ${index + 1}/${cards.length} 张 · 当前第 ${entry.stage + 1} 档 · 已答对 ${passed}</p>
      <section class="card flashcard" id="flashcard">
        <div class="flashcard-face" id="flashcard-face">
          <p class="question-label"><strong>${escapeHtml(question.prompt)}</strong></p>
          ${question.type === 'audio' ? `<p class="muted">${escapeHtml(question.hint.split('：')[0])}</p>` : ''}
          <p class="muted">先在心里想答案，再点下面的按钮翻面。</p>
        </div>
        <div class="actions">
          <button class="btn primary" id="flashcard-flip">${icon('back', 18, 'btn-ic')}翻面看答案</button>
          ${question.type === 'audio' ? `<button class="btn" id="flashcard-play">${icon('speaker', 18, 'btn-ic')}听一遍</button>` : ''}
        </div>
      </section>`);
    document.querySelector('#flashcard-play')?.addEventListener('click', () => audio.playQuestion(question.audio ?? ''));
    document.querySelector('#flashcard-flip')?.addEventListener('click', () => {
      const face = document.querySelector<HTMLElement>('#flashcard-face');
      if (!face) return;
      face.innerHTML = `
        <p class="flashcard-answer">${escapeHtml(question.options[question.answer])}</p>
        <p class="muted">${escapeHtml(question.hint)}</p>
        <div class="actions">
          <button class="btn primary" id="flashcard-ok">${icon('check', 18, 'btn-ic')}我答对了</button>
          <button class="btn" id="flashcard-no">还没记住</button>
        </div>`;
      document.querySelector('#flashcard-ok')?.addEventListener('click', () => {
        if (recordReviewCorrect(progress, question)) passed += 1;
        recordDailyAnswer(progress, { correct: true, review: true });
        saveProgress(progress);
        index += 1;
        render();
      });
      document.querySelector('#flashcard-no')?.addEventListener('click', () => {
        recordWrong(progress, question);
        recordDailyAnswer(progress, { correct: false, review: true });
        saveProgress(progress);
        index += 1;
        render();
      });
    });
  };

  render();
}

/** 情景对话角色扮演：对方台词朗读，孩子台词跟读并用词级评分，支持录音自评降级。 */
function renderDialogues(): void {
  let sceneIndex = 0;
  const dialogue = DIALOGUES[sceneIndex];
  let lineIndex = 0;
  let recognized = 0;
  let recorder: MediaRecorder | null = null;
  let lastAudioUrl: string | null = null;

  const stopAll = (): void => {
    window.speechSynthesis?.cancel();
    if (recorder && recorder.state !== 'inactive') { try { recorder.stop(); } catch { /* ignore */ } }
    if (lastAudioUrl) { URL.revokeObjectURL(lastAudioUrl); lastAudioUrl = null; }
  };

  const renderScene = (): void => {
    const dialogue = DIALOGUES[sceneIndex];
    lineIndex = 0;
    recognized = 0;
    const draw = (): void => {
      const line = dialogue.lines[lineIndex];
      toolboxShell('情景对话 · ' + dialogue.title, `
        <p class="muted">场景 ${sceneIndex + 1}/${DIALOGUES.length} · 第 ${lineIndex + 1}/${dialogue.lines.length} 轮 · ${escapeHtml(dialogue.a)}说一句，你来接 ${escapeHtml(dialogue.b)} 的台词。</p>
        <section class="card dialogue-card">
          <div class="dialogue-line other"><span>${escapeHtml(dialogue.a)}</span><strong>${escapeHtml(line.a)}</strong>
            <button class="time-speak" data-speak="${escapeHtml(line.a)}" aria-label="朗读对方台词">${icon('speaker', 15)}</button></div>
          <div class="dialogue-line mine"><span>${escapeHtml(dialogue.b)}（你）</span>
            <strong>${escapeHtml(line.zh)}<br><em class="dialogue-en">${escapeHtml(line.b)}</em></strong>
            <button class="time-speak" data-speak="${escapeHtml(line.b)}" aria-label="朗读参考台词">${icon('speaker', 15)}</button></div>
          <p class="muted" id="dialogue-status">先听对方说什么，再大声把英文台词说出来。</p>
          <div class="speak-result" id="dialogue-result" hidden></div>
          <div class="speak-actions">
            <button class="btn primary" id="dialogue-start">${icon('bubble', 18, 'btn-ic')}开始跟读</button>
            <button class="btn" id="dialogue-record">${icon('speaker', 16, 'btn-ic')}录音自评</button>
          </div>
          <div class="actions">
            <button class="btn small" id="dialogue-next">${lineIndex + 1 >= dialogue.lines.length ? '看结果' : '下一轮'}</button>
          </div>
        </section>`);
      app.querySelectorAll<HTMLButtonElement>('[data-speak]').forEach((button) => {
        button.addEventListener('click', () => speakEnglish(button.dataset.speak ?? ''));
      });
      const status = document.querySelector<HTMLElement>('#dialogue-status')!;
      const resultEl = document.querySelector<HTMLElement>('#dialogue-result')!;
      const startBtn = document.querySelector<HTMLButtonElement>('#dialogue-start')!;

      const showScore = (heard: string): void => {
        const score = scoreSpeech(line.b, heard);
        recognized += score.stars;
        resultEl.hidden = false;
        resultEl.innerHTML = `<div class="speak-stars">${'★'.repeat(score.stars)}${'☆'.repeat(3 - score.stars)}</div>
          <strong>${score.score} 分</strong>
          <p class="muted">参考台词：${escapeHtml(line.b)}</p>
          ${score.missed.length ? `<span class="speak-miss">漏读：${score.missed.map(escapeHtml).join(' · ')}</span>` : ''}`;
        status.textContent = score.stars >= 3 ? '说得非常像！' : '再听一遍，下一轮会更好。';
        startBtn.innerHTML = `${icon('bubble', 18, 'btn-ic')}再读一次`;
      };

      startBtn.addEventListener('click', () => {
        const SR = (window as unknown as {
          SpeechRecognition?: new () => SpeechRecognitionLike;
          webkitSpeechRecognition?: new () => SpeechRecognitionLike;
        }).SpeechRecognition ?? (window as unknown as {
          webkitSpeechRecognition?: new () => SpeechRecognitionLike;
        }).webkitSpeechRecognition;
        if (!SR) { status.textContent = '这个浏览器不支持语音识别，请用「录音自评」或大声跟读几遍。'; return; }
        try {
          const r = new SR();
          r.lang = 'en-US';
          r.interimResults = false;
          r.onresult = (e) => showScore(e.results[0]?.[0]?.transcript ?? '');
          r.onerror = () => { status.textContent = '没听清或连不上识别服务，可以点「录音自评」。'; };
          r.start();
          status.textContent = '在听你读…读完停一下。';
        } catch { status.textContent = '无法启动识别，请用「录音自评」。'; }
      });

      document.querySelector('#dialogue-record')?.addEventListener('click', () => {
        if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
          status.textContent = '这个浏览器不支持录音，大声跟读几遍也可以。';
          return;
        }
        void navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
          const chunks: Blob[] = [];
          recorder = new MediaRecorder(stream);
          recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
          recorder.onstop = () => {
            stream.getTracks().forEach((t) => t.stop());
            if (chunks.length) {
              lastAudioUrl = URL.createObjectURL(new Blob(chunks, { type: recorder?.mimeType || 'audio/webm' }));
              resultEl.hidden = false;
              resultEl.innerHTML = `<strong>录音自评</strong>
                <p class="muted">先听参考台词，再听自己的录音，看看像不像。</p>
                <div class="speak-actions">
                  <button class="btn small" id="dialogue-play-mine">${icon('speaker', 15, 'btn-ic')}播放我的录音</button>
                  <button class="btn small primary" data-self-grade="3">读得很像</button>
                  <button class="btn small" data-self-grade="2">还可以</button>
                </div>`;
              document.querySelector('#dialogue-play-mine')?.addEventListener('click', () => {
                if (lastAudioUrl) new Audio(lastAudioUrl).play().catch(() => undefined);
              });
              resultEl.querySelectorAll<HTMLButtonElement>('[data-self-grade]').forEach((b) => {
                b.addEventListener('click', () => {
                  recognized += Number(b.dataset.selfGrade);
                  status.textContent = '自评完成，继续下一轮吧。';
                });
              });
            }
          };
          recorder.start();
          status.textContent = '录音中，大声读出来！再点一次「录音自评」结束。';
          const recordBtn = document.querySelector<HTMLButtonElement>('#dialogue-record')!;
          recordBtn.textContent = '停止录音';
          recordBtn.onclick = () => {
            if (recorder && recorder.state === 'recording') recorder.stop();
            recordBtn.textContent = '录音自评';
            recordBtn.onclick = null;
          };
        }).catch(() => { status.textContent = '无法使用麦克风，可大声跟读几遍。'; });
      });

      document.querySelector('#dialogue-next')?.addEventListener('click', () => {
        stopAll();
        lineIndex += 1;
        if (lineIndex >= dialogue.lines.length) {
          toolboxShell('情景对话 · 完成', `
            <div class="result-banner"><strong>${escapeHtml(dialogue.title)} 完成，共 ${dialogue.lines.length} 轮。</strong><br>
              <span class="muted">累计星星 ${recognized} 颗。换个场景继续练吧！</span></div>
            <div class="actions">
              <button class="btn primary" id="dialogue-again">${icon('back', 18, 'btn-ic')}再练这个场景</button>
              <button class="btn" id="dialogue-other">换一个场景</button>
              <button class="btn" data-nav="toolbox">回百宝箱</button>
            </div>`);
          document.querySelector('#dialogue-again')?.addEventListener('click', () => renderScene());
          document.querySelector('#dialogue-other')?.addEventListener('click', () => {
            stopAll();
            sceneIndex = (sceneIndex + 1) % DIALOGUES.length;
            renderScene();
          });
          return;
        }
        draw();
      });
    };
    draw();
  };

  renderScene();
}

/** 单位换算器：输入数值，选择来源与目标单位，即时换算（温度走仿射公式）。 */
function renderConverter(): void {
  let groupIndex = 0;
  /** 默认从基准单位（factor=1）换算到同组第二个单位，例如 1 米 = 100 厘米。 */
  const defaultsOf = (g: typeof CONVERSION_GROUPS[number]): [string, string] => {
    const baseIndex = Math.max(0, g.units.findIndex((u) => u.factor === 1));
    return [g.units[baseIndex].id, g.units[(baseIndex + 1) % g.units.length].id];
  };
  let [fromId, toId] = defaultsOf(CONVERSION_GROUPS[0]);
  const draw = (): void => {
    const group = CONVERSION_GROUPS[groupIndex];
    toolboxShell('单位换算器', `
      <p class="muted">选一组单位，输入数字就能换算。长度、重量、容积、面积、速度按倍率，温度用公式。</p>
      <section class="card converter-card">
        <div class="converter-row">
          <label>单位类别
            <select id="conv-group">${CONVERSION_GROUPS.map((g, i) => `<option value="${i}" ${i === groupIndex ? 'selected' : ''}>${escapeHtml(g.group)}</option>`).join('')}</select>
          </label>
        </div>
        <div class="converter-row">
          <label>输入数值<input type="number" id="conv-value" value="1" step="any" inputmode="decimal"></label>
          <label>从<select id="conv-from">${group.units.map((u) => `<option value="${u.id}" ${u.id === fromId ? 'selected' : ''}>${escapeHtml(u.name)}</option>`).join('')}</select></label>
          <label>换算到<select id="conv-to">${group.units.map((u) => `<option value="${u.id}" ${u.id === toId ? 'selected' : ''}>${escapeHtml(u.name)}</option>`).join('')}</select></label>
        </div>
        <div class="result-banner" id="conv-result" role="status"></div>
      </section>`);
    const result = document.querySelector<HTMLElement>('#conv-result')!;
    const update = (): void => {
      const value = Number(document.querySelector<HTMLInputElement>('#conv-value')?.value);
      const out = convertUnit(value, group, fromId, toId);
      result.innerHTML = out === null
        ? '<span class="muted">请输入有效数字并选择两个不同单位。</span>'
        : `<strong>${escapeHtml(formatConverted(value))} ${escapeHtml(group.units.find((u) => u.id === fromId)?.name ?? '')}</strong>
           = <strong>${escapeHtml(formatConverted(out))} ${escapeHtml(group.units.find((u) => u.id === toId)?.name ?? '')}</strong>`;
    };
    document.querySelector('#conv-group')?.addEventListener('change', (e) => {
      stopAllAudio();
      groupIndex = Number((e.target as HTMLSelectElement).value);
      [fromId, toId] = defaultsOf(CONVERSION_GROUPS[groupIndex]);
      draw();
    });
    document.querySelector('#conv-from')?.addEventListener('change', (e) => {
      fromId = (e.target as HTMLSelectElement).value;
      update();
    });
    document.querySelector('#conv-to')?.addEventListener('change', (e) => {
      toId = (e.target as HTMLSelectElement).value;
      update();
    });
    document.querySelector('#conv-value')?.addEventListener('input', update);
    update();
  };
  draw();
}

/** 停止百宝箱内残留的语音朗读，避免换页后继续发声。 */
function stopAllAudio(): void {
  window.speechSynthesis?.cancel();
  audio.stopQuestion();
}

/** 主题词图鉴：按主题翻阅 120 道分类题里的词，异类词单独标记。 */
function renderThemes(): void {
  const atlas = buildThemeAtlas();
  let themeIndex = 0;
  const draw = (): void => {
    const group = atlas[themeIndex];
    toolboxShell('主题词图鉴', `
      <p class="muted">共 ${atlas.length} 个主题，来自闯关里的分类题。点小喇叭听发音；带「×」的是这个主题的异类词。</p>
      <div class="theme-tabs">
        ${atlas.map((g, i) => `<button class="theme-tab ${i === themeIndex ? 'active' : ''}" data-theme="${i}">${escapeHtml(g.name)} <span>${g.words.length}</span></button>`).join('')}
      </div>
      <section class="card">
        <h2>${escapeHtml(group.name)} · ${group.words.length} 词</h2>
        <p class="muted">${escapeHtml(group.hint)}</p>
        <div class="word-list">
          ${group.words.map((w) => `<span class="theme-word ${w.odd ? 'odd' : ''}">
            <strong>${escapeHtml(w.en)}</strong>${w.zh ? ` ${escapeHtml(w.zh)}` : ''}
            <button class="time-speak" data-speak="${escapeHtml(w.en)}" aria-label="朗读 ${escapeHtml(w.en)}">${icon('speaker', 14)}</button>
            ${w.odd ? '<em>× 异类</em>' : ''}</span>`).join('')}
        </div>
      </section>`);
    app.querySelectorAll<HTMLButtonElement>('[data-theme]').forEach((button) => {
      button.addEventListener('click', () => { themeIndex = Number(button.dataset.theme); draw(); });
    });
    app.querySelectorAll<HTMLButtonElement>('[data-speak]').forEach((button) => {
      button.addEventListener('click', () => speakEnglish(button.dataset.speak ?? ''));
    });
  };
  draw();
}

/** 词根词缀卡：前后缀逐个展示，点击翻面看例词。 */
function renderAffixes(): void {
  toolboxShell('词根词缀卡', `
    <p class="muted">${AFFIXES.length} 张卡：先猜意思，再点卡片翻面看例词。认识词缀，新单词就能猜个大概。</p>
    <div class="affix-grid">
      ${AFFIXES.map((card, i) => `
        <section class="card affix-card" data-affix="${i}">
          <span class="affix-badge ${card.type === '前缀' ? 'prefix' : 'suffix'}">${escapeHtml(card.type)}</span>
          <strong>${escapeHtml(card.affix)}</strong>
          <span class="muted">${escapeHtml(card.meaning)}</span>
          <div class="affix-examples" hidden>
            ${card.examples.map(([word, zh]) => `<span><strong>${escapeHtml(word)}</strong> ${escapeHtml(zh)}</span>`).join('')}
          </div>
        </section>`).join('')}
    </div>`);
  app.querySelectorAll<HTMLButtonElement>('[data-affix]').forEach((button) => {
    button.addEventListener('click', () => {
      const examples = button.querySelector<HTMLElement>('.affix-examples');
      if (examples) examples.hidden = !examples.hidden;
    });
  });
}

/** 词缀练习赛：60 道派生题逐题作答，答错时回看词缀卡讲解。 */
function startAffixQuiz(): void {
  const quiz = buildAffixQuiz();
  let index = 0;
  let correct = 0;

  const render = (): void => {
    if (index >= quiz.length) {
      toolboxShell('词缀练习赛 · 结果', `
        <div class="result-banner"><strong>完成 ${quiz.length} 题，答对 ${correct} 题。</strong><br>
          <span class="muted">${correct >= 48
            ? '词缀掌握得非常扎实！读到生词先拆一拆，很多词的意思能猜出来。'
            : '答错的题都会给出词缀卡讲解，再来一轮，正确率会更高。'}</span></div>
        <div class="actions">
          <button class="btn primary" id="affixquiz-retry">${icon('bolt', 20, 'btn-ic')}再练一轮</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      document.querySelector('#affixquiz-retry')?.addEventListener('click', startAffixQuiz);
      return;
    }

    const q = quiz[index];
    toolboxShell('词缀练习赛', `
      <p class="muted">12 个词缀 × 5 题 = ${quiz.length} 题。先自己想，再点选项。</p>
      <p class="muted">第 ${index + 1}/${quiz.length} 题 · 答对 ${correct}</p>
      <p class="question-label"><strong>${escapeHtml(q.prompt)}</strong></p>
      <div class="options">
        ${q.options.map((option, i) => `<button class="option" data-affixquiz-answer="${i}">${escapeHtml(option)}</button>`).join('')}
      </div>
      <div id="affixquiz-feedback"></div>`);

    app.querySelectorAll<HTMLButtonElement>('[data-affixquiz-answer]').forEach((button) => {
      button.addEventListener('click', () => {
        const picked = Number(button.dataset.affixquizAnswer);
        const ok = picked === q.answer;
        if (ok) correct += 1;
        const card = AFFIXES.find((a) => a.affix === q.affix);
        const hint = card
          ? `${card.affix}（${card.type}）= ${card.meaning}，如 ${card.examples.slice(0, 2).map(([w, zh]) => `${w}（${zh}）`).join('、')}`
          : '';
        const feedback = document.querySelector<HTMLElement>('#affixquiz-feedback');
        if (!feedback) return;
        feedback.innerHTML = `
          <div class="tense-feedback ${ok ? 'ok' : 'bad'}">
            <strong>${ok ? '答对了！' : `答错了，正确答案是 ${escapeHtml(q.options[q.answer])}`}</strong>
            <span>${escapeHtml(hint)}</span>
          </div>
          <div class="actions"><button class="btn small" id="affixquiz-next">${index + 1 >= quiz.length ? '看结果' : '下一题'}</button></div>`;
        app.querySelectorAll<HTMLButtonElement>('[data-affixquiz-answer]').forEach((b) => { b.disabled = true; });
        document.querySelector('#affixquiz-next')?.addEventListener('click', () => {
          index += 1;
          render();
        });
      });
    });
  };

  render();
}

/** 听写挑战赛：听发音、手写拼写，每轮 10 词，答完出结果。 */
function startDictation(): void {
  const round: DictationWord[] = buildDictationRound();
  let index = 0;
  let correct = 0;
  let wrong: DictationWord[] = [];

  const render = (): void => {
    if (index >= round.length) {
      toolboxShell('听写挑战赛 · 结果', `
        <div class="result-banner"><strong>听写 ${round.length} 词，写对 ${correct} 个。</strong><br>
          <span class="muted">${escapeHtml(dictationVerdict(correct, round.length))}</span></div>
        ${wrong.length ? `
          <section class="card">
            <h2>写错的词，再听一遍</h2>
            ${wrong.map((w) => `
              <p class="dictation-review">
                <button class="time-speak" data-dicta-speak="${escapeHtml(w.en)}" aria-label="朗读 ${escapeHtml(w.en)}">${icon('speaker', 15)}</button>
                <strong>${escapeHtml(w.en)}</strong> <span class="muted">${escapeHtml(w.zh)}</span>
              </p>`).join('')}
          </section>` : ''}
        <div class="actions">
          <button class="btn primary" id="dictation-retry">${icon('bolt', 20, 'btn-ic')}再来一轮</button>
          <button class="btn" data-nav="toolbox">回百宝箱</button>
        </div>`);
      document.querySelector('#dictation-retry')?.addEventListener('click', startDictation);
      app.querySelectorAll<HTMLButtonElement>('[data-dicta-speak]').forEach((button) => {
        button.addEventListener('click', () => audio.playQuestion(dictationAudio(button.dataset.dictaSpeak ?? '')));
      });
      return;
    }

    const word = round[index];
    toolboxShell('听写挑战赛', `
      <p class="muted">听发音，把单词拼出来。可以先多听几遍，写完再提交。</p>
      <p class="muted">第 ${index + 1}/${round.length} 词 · 写对 ${correct}</p>
      <div class="dictation-play">
        <button class="btn primary" id="dictation-speak">${icon('speaker', 22, 'btn-ic')}再听一遍</button>
        <span class="muted">中文意思：${escapeHtml(word.zh)}</span>
      </div>
      <input class="dictation-input" id="dictation-answer" type="text" autocomplete="off"
        autocapitalize="off" autocorrect="off" spellcheck="false"
        placeholder="在这里拼写单词" aria-label="拼写听到的单词" maxlength="20">
      <div id="dictation-feedback"></div>`);

    const replay = (): void => audio.playQuestion(dictationAudio(word.en));
    document.querySelector('#dictation-speak')?.addEventListener('click', replay);
    replay();

    const input = document.querySelector<HTMLInputElement>('#dictation-answer');
    const submit = (): void => {
      if (!input) return;
      const value = input.value;
      const ok = checkDictation(value, word.en);
      if (ok) correct += 1; else wrong.push(word);
      const feedback = document.querySelector<HTMLElement>('#dictation-feedback');
      if (!feedback) return;
      feedback.innerHTML = `
        <div class="tense-feedback ${ok ? 'ok' : 'bad'}">
          <strong>${ok ? '写对了！' : `正确拼写：${escapeHtml(word.en)}`}</strong>
          <span>${escapeHtml(word.en)} = ${escapeHtml(word.zh)}</span>
        </div>
        <div class="actions"><button class="btn small" id="dictation-next">${index + 1 >= round.length ? '看结果' : '下一个词'}</button></div>`;
      if (input) input.disabled = true;
      document.querySelector('#dictation-next')?.addEventListener('click', () => {
        index += 1;
        render();
      });
    };
    document.querySelector('#dictation-next')?.remove();
    input?.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        if (!document.querySelector('#dictation-next')) submit();
        else (document.querySelector('#dictation-next') as HTMLButtonElement)?.click();
      }
    });
    input?.insertAdjacentHTML('afterend', '<div class="actions"><button class="btn primary small" id="dictation-submit">提交</button></div>');
    document.querySelector('#dictation-submit')?.addEventListener('click', () => {
      if (!document.querySelector('#dictation-next')) submit();
      else (document.querySelector('#dictation-next') as HTMLButtonElement)?.click();
    });
    input?.focus();
  };

  render();
}

/** 学习里程碑：全部从现有 Progress 派生，不新增存档字段。 */
function renderMilestones(): void {
  const summary = reportSummary(progress);
  const review = reviewStats(progress);
  const streak = streakDays(progress);
  const milestones = [
    { name: '初次闯关', desc: '累计答对 10 题', now: progress.totalCorrect, target: 10, icon: 'sword' as IconName },
    { name: '小有成就', desc: '累计答对 100 题', now: progress.totalCorrect, target: 100, icon: 'star' as IconName },
    { name: '答题高手', desc: '累计答对 500 题', now: progress.totalCorrect, target: 500, icon: 'bolt' as IconName },
    { name: '坚持一周', desc: '连续打卡 7 天', now: streak, target: 7, icon: 'flame' as IconName },
    { name: '月度达人', desc: '连续打卡 30 天', now: streak, target: 30, icon: 'flag' as IconName },
    { name: '阅读起步', desc: '读通 5 篇短文', now: summary.readCount, target: 5, icon: 'book' as IconName },
    { name: '阅读之星', desc: '读通 20 篇短文', now: summary.readCount, target: 20, icon: 'book' as IconName },
    { name: '错题克星', desc: '掌握 10 道错题', now: review.mastered, target: 10, icon: 'shield' as IconName },
    { name: '徽章收藏家', desc: '解锁 10 枚徽章', now: summary.badgeCount, target: 10, icon: 'check' as IconName },
    { name: '词汇新星', desc: '完成一次词汇量测试', now: progress.vocabDone ? 1 : 0, target: 1, icon: 'magnifier' as IconName }
  ];
  const done = milestones.filter((m) => m.now >= m.target).length;
  toolboxShell('学习里程碑', `
    <div class="result-banner"><strong>已解锁 ${done}/${milestones.length} 个成长目标</strong><br>
      <span class="muted">进度来自你的闯关、阅读、错题本和徽章记录，每天自动更新。</span></div>
    <div class="milestone-grid">
      ${milestones.map((m) => {
        const reached = m.now >= m.target;
        const pct = Math.min(100, Math.round(m.now / m.target * 100));
        return `<section class="card milestone ${reached ? 'reached' : ''}">
          <span class="milestone-icon">${icon(m.icon, 26)}</span>
          <strong>${escapeHtml(m.name)}</strong>
          <span class="muted">${escapeHtml(m.desc)}</span>
          <div class="weak-track"><div class="weak-fill ${reached ? 'mint' : ''}" style="width:${pct}%"></div></div>
          <span class="milestone-count">${Math.min(m.now, m.target)}/${m.target}</span>
        </section>`;
      }).join('')}
    </div>`);
}

/** 生词本：闯关答错时自动收录的单词，按收录时间倒序翻阅，可逐条删除或一键清空。 */
function renderWordBook(): void {
  const words = listWords(progress);
  toolboxShell('我的生词本', `
    <div class="result-banner"><strong>共收录 ${words.length}/${MAX_WORDS} 个生词</strong><br>
      <span class="muted">闯关答错的题里能认出「英文词 + 中文意思」的，会自动收进这里（每个档案各记各的）。</span></div>
    ${words.length ? `
      <div class="wordbook-grid">
        ${words.map((entry) => `
          <section class="card word-card">
            <strong>${escapeHtml(entry.en)}</strong>
            <span class="muted">${escapeHtml(entry.zh)}</span>
            <button class="btn tiny word-remove" data-word-remove="${escapeHtml(entry.en)}" title="删除这个生词">${icon('trash', 13, 'btn-ic')}</button>
          </section>`).join('')}
      </div>
      <div class="actions">
        <button class="btn small danger" id="wordbook-clear">${icon('trash', 15, 'btn-ic')}清空生词本</button>
      </div>` : '<p class="muted">生词本还是空的。答错题别灰心，认识的词越答越多，生词本就越丰富。</p>'}`);
  app.querySelectorAll<HTMLButtonElement>('[data-word-remove]').forEach((button) => {
    button.addEventListener('click', () => {
      removeWord(progress, button.dataset.wordRemove ?? '');
      saveProgress(progress);
      renderWordBook();
    });
  });
  app.querySelector<HTMLButtonElement>('#wordbook-clear')?.addEventListener('click', () => {
    if (!window.confirm('确定清空生词本吗？')) return;
    clearWordBook(progress);
    saveProgress(progress);
    renderWordBook();
    toast('生词本已清空');
  });
}

/** 生词快闪测试：到期生词两向变式题，答对升档毕业、答错退回第一档。 */
function startWordQuiz(): void {
  const due = wordDue(progress);
  const items = buildWordQuiz(due, 10);
  if (!items.length) {
    toolboxShell('生词快闪测试', `
      <div class="result-banner">${escapeHtml(wordQuizVerdict(0, 0, 0))}</div>
      <div class="actions"><button class="btn" data-nav="toolbox">回百宝箱</button></div>`);
    return;
  }
  let index = 0;
  let correct = 0;
  let graduated = 0;

  const finish = (): void => {
    saveProgress(progress);
    toolboxShell('生词快闪测试 · 结果', `
      <div class="result-banner"><strong>完成 ${items.length} 题，答对 ${correct} 题。</strong><br>
        <span class="muted">${escapeHtml(wordQuizVerdict(items.length, correct, graduated))}</span></div>
      <div class="actions">
        <button class="btn primary" id="wordquiz-again">${icon('bolt', 20, 'btn-ic')}再来一轮</button>
        <button class="btn" data-nav="toolbox">回百宝箱</button>
      </div>`);
    document.querySelector('#wordquiz-again')?.addEventListener('click', startWordQuiz);
  };

  const render = (): void => {
    if (index >= items.length) { finish(); return; }
    const q = items[index];
    toolboxShell('生词快闪测试', `
      <p class="muted">第 ${index + 1}/${items.length} 题 · 生词毕业要走完 1 → 3 → 7 天三轮复习</p>
      <p class="question-label"><strong>${escapeHtml(q.prompt)}</strong></p>
      ${q.variant === 'en2zh' ? `<div class="actions"><button class="btn small" id="wordquiz-speak">${icon('speaker', 16, 'btn-ic')}听发音</button></div>` : ''}
      <div class="options">
        ${q.options.map((option, i) => `<button class="option" data-wordquiz-answer="${i}">${escapeHtml(option)}</button>`).join('')}
      </div>`);
    document.querySelector('#wordquiz-speak')?.addEventListener('click', () => speakEnglish(q.en));
    app.querySelectorAll<HTMLButtonElement>('[data-wordquiz-answer]').forEach((button) => {
      button.addEventListener('click', () => {
        const chosen = Number(button.dataset.wordquizAnswer);
        const ok = chosen === q.answer;
        if (ok) {
          correct += 1;
          if (recordWordCorrect(progress, q.en)) graduated += 1;
        } else {
          recordWordWrong(progress, q.en);
        }
        recordDailyAnswer(progress, { correct: ok, review: false });
        index += 1;
        render();
      });
    });
  };
  render();
}
