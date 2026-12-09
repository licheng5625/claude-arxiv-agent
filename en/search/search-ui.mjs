import { canonicalId, createSearchIndex, retrieve, search, tokenize } from './search-core.mjs';

const language = document.documentElement.lang.toLowerCase().startsWith('zh') ? 'zh' : 'en';
const asset = name => new URL(name, import.meta.url);
const create = (tag, className, text) => {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
};
const panel = create('section', 'paper-search');
panel.setAttribute('aria-labelledby', 'paperSearchHeading');
const heading = create('h2', '', 'Search the paper archive');
heading.id = 'paperSearchHeading';
const editions = create('nav', 'search-editions');
editions.setAttribute('aria-label', 'Paper editions');
for (const [code, name] of [['en', 'English'], ['zh', 'Chinese']]) {
    const link = create('a', '', name);
    link.href = new URL(`../../${code}/`, import.meta.url).href;
    if (code === language) link.setAttribute('aria-current', 'page');
    editions.append(link);
}
const description = create('p', 'search-description',
    'Find papers by question, topic, or arXiv ID. Search covers original abstracts and published editorial notes.');
const form = create('form', 'search-form');
form.setAttribute('role', 'search');
const label = create('label', 'search-label', 'Search this edition');
label.htmlFor = 'paperSearchQuery';
const input = create('input', 'search-input');
input.id = 'paperSearchQuery';
input.type = 'search';
input.maxLength = 500;
input.placeholder = 'How can agents remember previous tasks?';
input.autocomplete = 'off';
input.setAttribute('aria-describedby', 'paperSearchHelp');
const submit = create('button', 'search-submit', 'Search');
submit.type = 'submit';
const clear = create('button', 'search-clear', 'Clear results');
clear.type = 'button';
const fields = create('div', 'search-fields');
fields.append(input, submit, clear);
form.append(label, fields);
const help = create('p', 'search-help', language === 'zh'
    ? 'Semantic models download in the background (approximately 250 MB on first use, then cached). Queries are processed in your browser.'
    : 'Semantic search downloads approximately 120 MB on first use, then caches the model. Queries are processed in your browser.');
help.id = 'paperSearchHelp';
const status = create('p', 'search-status');
status.setAttribute('role', 'status');
status.setAttribute('aria-live', 'polite');
const actions = create('div', 'search-actions');
const retry = create('button', 'search-retry', 'Retry semantic search');
retry.type = 'button';
retry.hidden = true;
const cancel = create('button', 'search-cancel', 'Stop model loading');
cancel.type = 'button';
cancel.hidden = true;
actions.append(retry, cancel);
const results = create('div', 'search-results');
results.id = 'paperSearchResults';
results.hidden = true;
panel.append(editions, heading, description, form, help, status, actions, results);
const header = document.querySelector('.site-header');
if (header) header.after(panel);
else document.body.prepend(panel);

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
let automaticWarmupAllowed = true;
const LOAD_TIMEOUT = 300000;

function setStatus(message) { status.textContent = message; }

async function loadIndex() {
    indexPromise ||= (async () => {
        const response = await fetch(asset('index.json'));
        if (!response.ok) throw new Error('The paper index is unavailable. Please try searching again.');
        const bytes = await response.arrayBuffer();
        const corpus = JSON.parse(new TextDecoder().decode(bytes));
        if (corpus.language !== language) throw new Error('The search index does not match this edition. Reload the page.');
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
    return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}/.test(value) ? value.slice(0, 10) : 'unknown';
}

function render(items, mode) {
    results.replaceChildren();
    results.hidden = false;
    const summary = create('p', 'search-result-summary', items.length
        ? `${items.length} ${items.length === 1 ? 'paper' : 'papers'} · ${mode}`
        : 'No matching papers found. Try a more specific topic or an arXiv ID.');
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
        const metadata = create('p', 'search-result-meta', `${paper.id} · ${paper.kind === 'shortlist' ? 'Shortlist' : 'Featured'} · Published ${dateLabel(paper.published_at)} · Curated ${dateLabel(paper.curated_at || paper.date)}`);
        card.append(title, metadata);
        if (paper.original_title && paper.original_title !== paper.title) {
            card.append(create('p', 'search-original-title', paper.original_title));
        }
        for (const snippet of result.snippets) {
            const block = create('div', 'search-snippet');
            block.append(create('p', 'search-snippet-label', `${snippet.source === 'arxiv' ? 'arXiv' : 'Editorial'} · ${snippet.section}`),
                create('p', 'search-snippet-text', snippet.text));
            if (snippet.source === 'arxiv' && safeLink(paper.original_url)) {
                const source = create('a', 'search-source-link', 'Original abstract');
                source.href = safeLink(paper.original_url);
                source.target = '_blank';
                source.rel = 'noopener noreferrer';
                block.append(source);
            }
            card.append(block);
        }
        const heatValue = typeof paper.hf_upvotes === 'number' ? `${paper.hf_upvotes} HF upvotes` : 'HF upvotes unknown';
        const heat = ['legacy', 'stale'].includes(paper.hf_status) ? heatValue + ' (historical count)' : heatValue;
        const checked = paper.hf_checked_at ? ` · Checked ${dateLabel(paper.hf_checked_at)}` : '';
        card.append(create('p', 'search-heat', heat + checked));
        if (result.exact) card.append(create('p', 'search-score', 'Exact arXiv ID match'));
        else {
            const detail = create('details', 'search-score-detail');
            detail.append(create('summary', '', `Ranking score ${result.score.toFixed(1)}`));
            const score = result.breakdown;
            detail.append(create('p', '', `Relevance ${score.relevance.toFixed(1)} / 70 + freshness ${score.freshness.toFixed(1)} / 10 + popularity ${score.popularity.toFixed(1)} / 20${score.shortlist ? ` − shortlist adjustment ${score.shortlist.toFixed(1)}` : ''}. This is a ranking score, not a probability.`));
            card.append(detail);
        }
        results.append(card);
    }
}

function lexicalResults(query) {
    render(search(index, query), canonicalId(query) ? 'Exact ID lookup' : 'Keyword results');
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
    timeout = setTimeout(() => stopWorker('Semantic search timed out. Keyword search is still available.'), LOAD_TIMEOUT);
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
                'Keyword results are ready. Preparing semantic search in the background…');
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
                    render(keywordResults, 'Keyword results');
                    setStatus('Exact terms matched. No additional semantic matches were found.');
                    return;
                }
            }
            render(semanticResults, message.mode === 'reranked'
                ? 'Semantic results with multilingual reranking' : 'Semantic results');
            setStatus(message.mode === 'semantic-fallback'
                ? 'Semantic results are ready. Multilingual reranking is unavailable; retry to enable it.'
                : 'Semantic results are ready. Ranked by relevance, publication date, and community interest.');
            retry.hidden = message.mode !== 'semantic-fallback';
            return;
        }
        if (message.type === 'error') {
            if (message.id !== 0 && message.id !== generation) return;
            if (message.id === 0 && currentSemantic) return;
            stopWorker(activeQuery ? 'Semantic search is unavailable. Keyword search is still available.' : '', Boolean(activeQuery));
        }
    };
    worker.onerror = () => {
        if (worker === instance) stopWorker('Semantic search could not start. Keyword search is still available.');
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
    } catch { stopWorker('Semantic search could not start. Keyword search is still available.'); }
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
        setStatus(workerReady ? 'Keyword results are ready. Finding semantic matches…'
            : 'Keyword results are ready. Loading semantic models…');
    } catch { stopWorker('Semantic search could not start. Keyword search is still available.'); }
}

async function submitQuery() {
    const query = input.value.trim();
    if (!query) { reset(); return; }
    const id = ++generation;
    activeQuery = query;
    currentSemantic = false;
    pendingSearch = 0;
    results.hidden = true;
    setStatus('Loading the paper index…');
    try {
        await loadIndex();
        if (id !== generation) return;
        lexicalResults(query);
        if (canonicalId(query)) {
            setStatus('Exact arXiv ID lookup complete.');
            if (!warmupStarted) clearTimeout(timeout);
            cancel.hidden = !warmupStarted;
        } else if (modelStopped) setStatus('Keyword results are ready. Retry semantic search to compare by meaning.');
        else runSemantic(id, query);
    } catch (error) {
        if (id === generation) setStatus(error.message || 'Search is unavailable. Please try again.');
    }
}

function reset() {
    const wasBusy = pendingSearch || warmupStarted;
    ++generation;
    activeQuery = '';
    pendingSearch = 0;
    currentSemantic = false;
    input.value = '';
    results.replaceChildren();
    results.hidden = true;
    clearTimeout(timeout);
    cancel.hidden = true;
    retry.hidden = true;
    if (worker && (wasBusy || !workerReady)) stopWorker('', false);
    modelStopped = false;
    automaticWarmupAllowed = false;
    setStatus('');
    input.focus();
}

form.addEventListener('submit', event => { event.preventDefault(); submitQuery(); });
clear.addEventListener('click', reset);
input.addEventListener('search', () => { if (!input.value) reset(); });
cancel.addEventListener('click', () => stopWorker('Model loading stopped. Keyword search is still available.'));
retry.addEventListener('click', () => {
    stopWorker('', false);
    modelStopped = false;
    if (activeQuery && index) runSemantic(++generation, activeQuery);
    else warmup();
});
if (language === 'zh') {
    const start = () => {
        const prepare = () => { if (automaticWarmupAllowed) warmup(); };
        if ('requestIdleCallback' in window) window.requestIdleCallback(prepare, { timeout: 3000 });
        else setTimeout(prepare, 500);
    };
    if (document.readyState === 'complete') start();
    else window.addEventListener('load', start, { once: true });
}
