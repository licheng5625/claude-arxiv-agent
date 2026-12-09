import { canonicalId, createSearchIndex, retrieve, search, tokenize } from './search-core.mjs';
import { selectDisplaySnippet } from './search-presentation.mjs';

const language = document.documentElement.lang.toLowerCase().startsWith('zh') ? 'zh' : 'en';
const copy = language === 'zh' ? {
    heading: '检索历史论文',
    description: '输入问题、主题或 arXiv ID，检索论文原始摘要和站内解读。',
    label: '检索中文版论文', placeholder: '智能体如何记住之前的任务？',
    search: '搜索', clear: '清除结果', retry: '重试语义检索', cancel: '停止加载',
    indexUnavailable: '暂时无法加载论文索引，请重试。',
    editionMismatch: '检索索引与当前页面不一致，请刷新页面。',
    unknown: '未知', empty: '没有找到匹配的论文，请尝试更具体的主题或 arXiv ID。',
    count: count => `${count} 篇论文`, shortlist: '候补', featured: '精选',
    published: '发表', curated: '收录', editorial: '站内解读', original: '原始摘要',
    editorialUnavailable: '暂无中文解读，可查看原始摘要。',
    upvotes: count => `HF 点赞 ${count}`, unknownUpvotes: 'HF 点赞暂无数据',
    historical: '（历史数据）', checked: '更新', exact: 'arXiv ID 精确匹配',
    ranking: '排序得分', relevance: '相关性', freshness: '时间', popularity: '热度',
    penalty: '候补扣分',
    exactMode: '精确匹配', keywordMode: '关键词结果', semanticMode: '语义检索结果',
    rerankedMode: '语义检索与相关性重排',
    timeout: '语义检索超时，仍可使用关键词检索。',
    preparing: '已显示关键词结果，正在准备语义检索……',
    termsMatched: '已找到匹配的关键词，暂无更多语义检索结果。',
    rerankUnavailable: '已显示语义检索结果，相关性重排暂不可用，可重试。',
    ready: '已按相关性、发表时间和热度排序。',
    unavailable: '语义检索暂不可用，仍可使用关键词检索。',
    startFailed: '无法启动语义检索，仍可使用关键词检索。',
    finding: '已显示关键词结果，正在查找语义匹配……',
    loading: '正在加载论文索引……', exactDone: 'arXiv ID 精确查找完成。',
    retryPrompt: '已显示关键词结果，可重试语义检索。',
    searchFailed: '检索暂不可用，请重试。', stopped: '已停止加载，仍可使用关键词检索。',
    sections: { 'Original title': '原始标题', Abstract: '摘要', Reason: '入选理由',
        'Editorial summary': '内容简介', Problem: '问题', Method: '方法', Result: '结果',
        Takeaway: '结论', Title: '标题' },
} : {
    heading: 'Search the paper archive',
    description: 'Find papers by question, topic, or arXiv ID. Search covers original abstracts and published editorial notes.',
    label: 'Search the English edition', placeholder: 'How can agents remember previous tasks?',
    search: 'Search', clear: 'Clear results', retry: 'Retry semantic search', cancel: 'Stop loading',
    indexUnavailable: 'The paper index is unavailable. Please try searching again.',
    editionMismatch: 'The search index does not match this edition. Reload the page.',
    unknown: 'unknown', empty: 'No matching papers found. Try a more specific topic or an arXiv ID.',
    count: count => `${count} ${count === 1 ? 'paper' : 'papers'}`, shortlist: 'Shortlist', featured: 'Featured',
    published: 'Published', curated: 'Curated', editorial: 'Editorial', original: 'Original abstract',
    upvotes: count => `${count} HF upvotes`, unknownUpvotes: 'HF upvotes unknown',
    historical: ' (historical count)', checked: 'Checked', exact: 'Exact arXiv ID match',
    ranking: 'Ranking score', relevance: 'Relevance', freshness: 'freshness', popularity: 'popularity',
    penalty: 'shortlist adjustment',
    exactMode: 'Exact ID lookup', keywordMode: 'Keyword results', semanticMode: 'Semantic results',
    rerankedMode: 'Semantic results with relevance reranking',
    timeout: 'Semantic search timed out. Keyword search is still available.',
    preparing: 'Keyword results are ready. Preparing semantic search…',
    termsMatched: 'Exact terms matched. No additional semantic matches were found.',
    rerankUnavailable: 'Semantic results are ready. Relevance reranking is unavailable; retry to enable it.',
    ready: 'Semantic results are ready. Ranked by relevance, publication date, and community interest.',
    unavailable: 'Semantic search is unavailable. Keyword search is still available.',
    startFailed: 'Semantic search could not start. Keyword search is still available.',
    finding: 'Keyword results are ready. Finding semantic matches…',
    loading: 'Loading the paper index…', exactDone: 'Exact arXiv ID lookup complete.',
    retryPrompt: 'Keyword results are ready. Retry semantic search to compare by meaning.',
    searchFailed: 'Search is unavailable. Please try again.', stopped: 'Loading stopped. Keyword search is still available.',
    sections: {},
};
const asset = name => new URL(name, import.meta.url);
const create = (tag, className, text) => {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
};
const panel = create('section', 'paper-search');
panel.id = 'paperSearchPanel';
panel.setAttribute('aria-labelledby', 'paperSearchPanelHeading');
const headerForm = document.getElementById('paperSearchForm');
const headerInput = document.getElementById('paperSearchQuery');
const mount = document.getElementById('paperSearchMount');
const integrated = Boolean(headerForm && headerInput && mount);
const heading = create('h2', '', copy.heading);
heading.id = 'paperSearchPanelHeading';
const description = create('p', 'search-description', copy.description);
description.id = 'paperSearchDescription';
const form = integrated ? headerForm : create('form', 'search-form');
form.id = 'paperSearchForm';
form.setAttribute('role', 'search');
const label = create('label', 'search-label', copy.label);
label.htmlFor = 'paperSearchQuery';
const input = integrated ? headerInput : create('input', 'search-input');
input.id = 'paperSearchQuery';
input.type = 'search';
input.maxLength = 500;
if (!input.placeholder) input.placeholder = copy.placeholder;
input.autocomplete = 'off';
input.setAttribute('aria-label', copy.label);
input.setAttribute('aria-controls', 'paperSearchResults');
const submit = create('button', 'search-submit', copy.search);
submit.type = 'submit';
const clear = create('button', 'search-clear', copy.clear);
clear.type = 'button';
const toolbar = create('div', 'search-toolbar');
toolbar.append(heading, clear);
panel.append(toolbar);
if (integrated) {
    panel.classList.add('paper-search--integrated');
    panel.hidden = true;
    mount.append(panel);
} else {
    panel.classList.add('paper-search--standalone');
    input.setAttribute('aria-describedby', description.id);
    const fields = create('div', 'search-fields');
    fields.append(input, submit);
    form.append(label, fields);
    panel.append(description, form);
    clear.hidden = true;
    const header = document.querySelector('.site-header');
    if (header) header.after(panel);
    else document.body.prepend(panel);
}
const status = create('p', 'search-status');
status.setAttribute('role', 'status');
status.setAttribute('aria-live', 'polite');
const actions = create('div', 'search-actions');
const retry = create('button', 'search-retry', copy.retry);
retry.type = 'button';
retry.hidden = true;
const cancel = create('button', 'search-cancel', copy.cancel);
cancel.type = 'button';
cancel.hidden = true;
actions.append(retry, cancel);
const results = create('div', 'search-results');
results.id = 'paperSearchResults';
results.hidden = true;
panel.append(status, actions, results);

let indexPromise;
let index;
let corpusHash;
let worker;
let workerReady = false;
let generation = 0;
let activeQuery = '';
let currentSemantic = false;
let timeout;
let pendingSearch = 0;
let modelStopped = false;
let warmupStarted = false;
let inputTimer;
let searchVisible = false;
const LOAD_TIMEOUT = 300000;

function setStatus(message) { status.textContent = message; }

function setActive(active, restoreScroll = false) {
    clear.hidden = !active;
    if (!integrated) return;
    if (active !== searchVisible) {
        window.dispatchEvent(new CustomEvent('paper-search-state', { detail: { active, restoreScroll } }));
        searchVisible = active;
    }
    panel.hidden = !active;
}

async function loadIndex() {
    indexPromise ||= (async () => {
        const response = await fetch(asset('index.json'));
        if (!response.ok) throw new Error(copy.indexUnavailable);
        const bytes = await response.arrayBuffer();
        const corpus = JSON.parse(new TextDecoder().decode(bytes));
        if (corpus.language !== language) throw new Error(copy.editionMismatch);
        const digest = await crypto.subtle.digest('SHA-256', bytes);
        corpusHash = Array.from(new Uint8Array(digest), value => value.toString(16).padStart(2, '0')).join('');
        index = createSearchIndex(corpus);
        return index;
    })().catch(error => { indexPromise = null; throw error; });
    return indexPromise;
}

function safeLink(href) {
    if (typeof href !== 'string' || !href) return null;
    try {
        const url = new URL(href, import.meta.url);
        if (url.origin === location.origin && ['http:', 'https:'].includes(url.protocol)) return url.href;
        if (url.protocol === 'https:' && url.hostname === 'arxiv.org') return url.href;
    } catch { /* Invalid links are omitted while source text remains visible. */ }
    return null;
}

function dateLabel(value) {
    return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}/.test(value) ? value.slice(0, 10) : copy.unknown;
}

function render(items, mode) {
    results.replaceChildren();
    results.hidden = false;
    const summary = create('p', 'search-result-summary', items.length
        ? `${copy.count(items.length)} · ${mode}` : copy.empty);
    results.append(summary);
    for (const result of items) {
        const paper = result.document;
        const card = create('article', 'search-result');
        const title = create('h3');
        const href = safeLink(paper.href);
        const link = create(href ? 'a' : 'span', '', paper.title || paper.original_title || paper.id);
        if (href) {
            link.href = href;
            if (new URL(href).origin !== location.origin) { link.target = '_blank'; link.rel = 'noopener noreferrer'; }
        }
        title.append(link);
        const metadata = create('p', 'search-result-meta', `${paper.id} · ${paper.kind === 'shortlist' ? copy.shortlist : copy.featured} · ${copy.published} ${dateLabel(paper.published_at)} · ${copy.curated} ${dateLabel(paper.curated_at || paper.date)}`);
        card.append(title, metadata);
        if (paper.original_title && paper.original_title !== paper.title) {
            card.append(create('p', 'search-original-title', paper.original_title));
        }
        const snippet = selectDisplaySnippet(result, activeQuery, language);
        const block = create('div', 'search-snippet');
        if (snippet) {
            block.append(create('p', 'search-snippet-label', `${snippet.source === 'arxiv' ? 'arXiv' : copy.editorial} · ${copy.sections[snippet.section] || snippet.section}`),
                create('p', 'search-snippet-text', snippet.text));
        } else if (language === 'zh') {
            block.append(create('p', 'search-snippet-text', copy.editorialUnavailable));
        }
        const originalUrl = safeLink(paper.original_url);
        if (originalUrl && (language === 'zh' || snippet?.source === 'arxiv')) {
            const source = create('a', 'search-source-link', copy.original);
            source.href = originalUrl;
            source.target = '_blank';
            source.rel = 'noopener noreferrer';
            block.append(source);
        }
        card.append(block);
        const heatValue = typeof paper.hf_upvotes === 'number' ? copy.upvotes(paper.hf_upvotes) : copy.unknownUpvotes;
        const heat = ['legacy', 'stale'].includes(paper.hf_status) ? heatValue + copy.historical : heatValue;
        const checked = paper.hf_checked_at ? ` · ${copy.checked} ${dateLabel(paper.hf_checked_at)}` : '';
        card.append(create('p', 'search-heat', heat + checked));
        if (result.exact) card.append(create('p', 'search-score', copy.exact));
        else {
            const detail = create('details', 'search-score-detail');
            detail.append(create('summary', '', `${copy.ranking} ${result.score.toFixed(1)}`));
            const score = result.breakdown;
            detail.append(create('p', '', `${copy.relevance} ${score.relevance.toFixed(1)} / 70 + ${copy.freshness} ${score.freshness.toFixed(1)} / 10 + ${copy.popularity} ${score.popularity.toFixed(1)} / 20${score.shortlist ? ` − ${copy.penalty} ${score.shortlist.toFixed(1)}` : ''}`));
            card.append(detail);
        }
        results.append(card);
    }
}

function lexicalResults(query) {
    render(search(index, query), canonicalId(query) ? copy.exactMode : copy.keywordMode);
}

function stopWorker(message, allowRetry = true) {
    clearTimeout(timeout);
    worker?.terminate();
    worker = null;
    workerReady = false;
    warmupStarted = false;
    pendingSearch = 0;
    cancel.hidden = true;
    retry.hidden = !allowRetry;
    modelStopped = true;
    currentSemantic = false;
    if (activeQuery && index) lexicalResults(activeQuery);
    if (message) setStatus(message);
}

function armTimeout() {
    clearTimeout(timeout);
    timeout = setTimeout(() => stopWorker(activeQuery ? copy.timeout : '', Boolean(activeQuery)), LOAD_TIMEOUT);
}

function ensureWorker() {
    if (worker) return worker;
    worker = new Worker(asset('search-worker.mjs'), { type: 'module' });
    const instance = worker;
    worker.onmessage = event => {
        if (worker !== instance) return;
        const message = event.data;
        if (message.type === 'progress') {
            if (activeQuery && !currentSemantic && !canonicalId(activeQuery)) setStatus(
                copy.preparing);
            return;
        }
        if (message.type === 'ready') {
            workerReady = true;
            warmupStarted = false;
            cancel.hidden = true;
            if (!pendingSearch) clearTimeout(timeout);
            if (activeQuery && index && !canonicalId(activeQuery) && !pendingSearch) runSemantic(generation, activeQuery);
            return;
        }
        if (message.type === 'results') {
            if (message.id !== generation || !activeQuery) return;
            clearTimeout(timeout);
            pendingSearch = 0;
            cancel.hidden = true;
            retry.hidden = true;
            workerReady = true;
            currentSemantic = true;
            const semanticResults = search(index, activeQuery, { semanticScores: message.scores });
            if (!semanticResults.length) {
                const keywordResults = search(index, activeQuery);
                if (keywordResults.length && tokenize(activeQuery).length <= 3) {
                    render(keywordResults, copy.keywordMode);
                    setStatus(copy.termsMatched);
                    return;
                }
            }
            render(semanticResults, message.mode === 'reranked'
                ? copy.rerankedMode : copy.semanticMode);
            setStatus(message.mode === 'semantic-fallback'
                ? copy.rerankUnavailable : copy.ready);
            retry.hidden = message.mode !== 'semantic-fallback';
            return;
        }
        if (message.type === 'error') {
            if (message.id !== 0 && message.id !== generation) return;
            if (message.id === 0 && currentSemantic) return;
            stopWorker(activeQuery ? copy.unavailable : '', Boolean(activeQuery));
        }
    };
    worker.onerror = () => {
        if (worker === instance) stopWorker(activeQuery ? copy.startFailed : '', Boolean(activeQuery));
    };
    return worker;
}

function warmup() {
    if (modelStopped || warmupStarted || workerReady) return;
    try {
        warmupStarted = true;
        ensureWorker().postMessage({ type: 'warmup', language, id: 0 });
        cancel.hidden = !activeQuery;
        armTimeout();
    } catch { stopWorker(activeQuery ? copy.startFailed : '', Boolean(activeQuery)); }
}

function runSemantic(id, query) {
    if (modelStopped || !index || canonicalId(query)) return;
    try {
        pendingSearch = id;
        ensureWorker().postMessage({ type: 'search', id, language, query, chunks: index.corpus.chunks, documents: index.corpus.documents,
            corpusHash, lexical: retrieve(index, query, { limit: 50 }) });
        cancel.hidden = false;
        retry.hidden = true;
        armTimeout();
        setStatus(workerReady ? copy.finding : copy.preparing);
    } catch { stopWorker(copy.startFailed); }
}

async function submitQuery() {
    clearTimeout(inputTimer);
    const query = input.value.trim();
    if (!query) { reset({ focus: false }); return; }
    const id = ++generation;
    activeQuery = query;
    currentSemantic = false;
    pendingSearch = 0;
    results.hidden = true;
    retry.hidden = true;
    setActive(true);
    setStatus(copy.loading);
    try {
        await loadIndex();
        if (id !== generation) return;
        lexicalResults(query);
        if (canonicalId(query)) {
            setStatus(copy.exactDone);
            if (!warmupStarted) clearTimeout(timeout);
            cancel.hidden = !warmupStarted;
        } else if (modelStopped) {
            retry.hidden = false;
            setStatus(copy.retryPrompt);
        }
        else runSemantic(id, query);
    } catch (error) {
        if (id === generation) setStatus([copy.indexUnavailable, copy.editionMismatch].includes(error.message)
            ? error.message : copy.searchFailed);
    }
}

function reset({ focus = true, restoreScroll = true } = {}) {
    const wasSearching = Boolean(pendingSearch);
    clearTimeout(inputTimer);
    ++generation;
    activeQuery = '';
    pendingSearch = 0;
    currentSemantic = false;
    input.value = '';
    results.replaceChildren();
    results.hidden = true;
    if (!warmupStarted) clearTimeout(timeout);
    cancel.hidden = true;
    retry.hidden = true;
    if (worker && wasSearching) stopWorker('', false);
    modelStopped = false;
    setStatus('');
    setActive(false, restoreScroll);
    if (focus) input.focus({ preventScroll: true });
}

form.addEventListener('submit', event => { event.preventDefault(); submitQuery(); });
clear.addEventListener('click', () => reset());
input.addEventListener('input', () => {
    clearTimeout(inputTimer);
    if (!input.value.trim()) { reset({ focus: false }); return; }
    ++generation;
    activeQuery = '';
    currentSemantic = false;
    retry.hidden = true;
    cancel.hidden = true;
    if (!warmupStarted && !pendingSearch) clearTimeout(timeout);
    results.hidden = true;
    setActive(true);
    setStatus(copy.loading);
    inputTimer = setTimeout(submitQuery, 240);
});
input.addEventListener('search', () => { if (!input.value) reset({ focus: false }); });
input.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
        event.preventDefault();
        reset({ focus: false });
        input.blur();
    }
});
window.addEventListener('paper-navigation', () => reset({ focus: false, restoreScroll: false }));
results.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const url = new URL(link.href);
    if (url.origin === location.origin && url.pathname === location.pathname && url.hash) {
        event.preventDefault();
        reset({ focus: false, restoreScroll: false });
        if (location.hash === url.hash) window.dispatchEvent(new HashChangeEvent('hashchange'));
        else location.hash = url.hash;
    }
});
cancel.addEventListener('click', () => stopWorker(copy.stopped));
retry.addEventListener('click', () => {
    stopWorker('', false);
    modelStopped = false;
    if (activeQuery && index) runSemantic(++generation, activeQuery);
    else warmup();
});
if (language === 'zh') {
    const start = () => {
        const prepare = () => warmup();
        if ('requestIdleCallback' in window) window.requestIdleCallback(prepare, { timeout: 3000 });
        else setTimeout(prepare, 500);
    };
    if (document.readyState === 'complete') start();
    else window.addEventListener('load', start, { once: true });
}
