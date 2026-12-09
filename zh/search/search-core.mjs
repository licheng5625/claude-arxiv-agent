const STOP_WORDS = new Set('a an and are as at be been by can do does for from has have how i in into is it its of on or our that the their them these this to was we were what when where which with would you your'.split(' '));
const ARXIV_ID = /^(?:\d{2}(?:0[1-9]|1[0-2])\.\d{4,5}|[a-z][a-z.-]*\/\d{2}(?:0[1-9]|1[0-2])\d{3})(?:v[1-9]\d*)?$/i;
export const DEFAULT_SHORTLIST_PENALTY = 5;
export const SEMANTIC_THRESHOLD = 0.4;

export function canonicalId(query) {
    let value = String(query).trim().replace(/^arxiv:\s*/i, '');
    if (/^https?:\/\//i.test(value)) {
        try {
            const url = new URL(value);
            if (!['arxiv.org', 'www.arxiv.org', 'export.arxiv.org'].includes(url.hostname) || url.username || url.password) return null;
            const match = url.pathname.match(/^\/(?:abs|pdf)\/(.+)$/);
            if (!match) return null;
            value = decodeURIComponent(match[1]).replace(/\.pdf$/i, '');
        } catch { return null; }
    }
    return ARXIV_ID.test(value) ? value.replace(/v[1-9]\d*$/i, '').toLowerCase() : null;
}

export function tokenize(text) {
    const tokens = [];
    for (const run of String(text).normalize('NFKC').toLowerCase().match(/[\p{Script=Han}]+|(?:(?!\p{Script=Han})[\p{L}\p{N}])+/gu) || []) {
        if (/\p{Script=Han}/u.test(run)) {
            const characters = Array.from(run);
            if (characters.length === 1) tokens.push(run);
            for (let i = 0; i < characters.length - 1; i++) tokens.push(characters[i] + characters[i + 1]);
        } else if (!STOP_WORDS.has(run)) tokens.push(run);
    }
    return tokens;
}

export function createSearchIndex(corpus) {
    if (corpus?.version !== 2 || !Array.isArray(corpus.documents) || !Array.isArray(corpus.chunks)) {
        throw new Error('Unsupported search index. Reload the page.');
    }
    const frequency = new Map();
    const rows = corpus.chunks.map(chunk => {
        if (!Number.isInteger(chunk.document) || !corpus.documents[chunk.document] || typeof chunk.text !== 'string') {
            throw new Error('Invalid search passage. Reload the page.');
        }
        const tokens = tokenize(chunk.text);
        const terms = new Map();
        for (const token of tokens) terms.set(token, (terms.get(token) || 0) + 1);
        for (const token of terms.keys()) frequency.set(token, (frequency.get(token) || 0) + 1);
        return { terms, length: tokens.length };
    });
    const averageLength = rows.reduce((total, row) => total + row.length, 0) / (rows.length || 1) || 1;
    return { corpus, rows, frequency, averageLength };
}

function lexicalScores(index, query) {
    const terms = [...new Set(tokenize(query))];
    return index.rows.map(row => terms.reduce((score, term) => {
        const count = row.terms.get(term) || 0;
        if (!count) return score;
        const documents = index.frequency.get(term) || 0;
        const idf = Math.log(1 + (index.rows.length - documents + 0.5) / (documents + 0.5));
        return score + idf * count * 2.2 / (count + 1.2 * (0.25 + 0.75 * row.length / index.averageLength));
    }, 0));
}

export function retrieve(index, query, { semanticScores, limit = 50 } = {}) {
    const scores = semanticScores || lexicalScores(index, query);
    return index.corpus.chunks.map((_, chunk) => chunk)
        .filter(chunk => Number.isFinite(scores[chunk]) && scores[chunk] > 0)
        .sort((a, b) => scores[b] - scores[a] || a - b).slice(0, limit);
}

function originalAbstract(chunk) {
    return chunk.source === 'arxiv' && chunk.section === 'Abstract';
}

function snippet(index, chunkIndex, relevance) {
    const chunk = index.corpus.chunks[chunkIndex];
    const document = index.corpus.documents[chunk.document];
    let text = chunk.text;
    for (const title of [document.original_title, document.title]) {
        if (title && text.startsWith(title + '\n')) text = text.slice(title.length + 1);
    }
    return { chunk: chunkIndex, section: chunk.section, source: chunk.source, text, relevance };
}

function bonuses(document, now) {
    const published = typeof document.published_at === 'string' ? Date.parse(document.published_at) : NaN;
    const age = Number.isFinite(published) ? Math.max(0, (now - published) / 86400000) : null;
    const freshness = age === null ? 0 : Math.pow(0.5, age / 90);
    const upvotes = typeof document.hf_upvotes === 'number' && Number.isFinite(document.hf_upvotes) && document.hf_upvotes >= 0
        ? document.hf_upvotes : null;
    return { freshness, popularity: upvotes === null ? 0 : Math.min(1, Math.log1p(upvotes) / Math.log1p(100)), upvotes };
}

export function search(index, query, { semanticScores, relevanceScores, penalty = DEFAULT_SHORTLIST_PENALTY,
    now = Date.now(), limit = 10, threshold = SEMANTIC_THRESHOLD } = {}) {
    if (!String(query).trim()) return [];
    const canonical = canonicalId(query);
    const { documents, chunks } = index.corpus;
    if (canonical) {
        const documentIndex = documents.findIndex(document => canonicalId(document.id || document.arxiv_id) === canonical);
        if (documentIndex < 0) return [];
        const candidates = chunks.map((chunk, i) => ({ chunk, i })).filter(item => item.chunk.document === documentIndex)
            .sort((a, b) => Number(originalAbstract(b.chunk)) - Number(originalAbstract(a.chunk)) || a.i - b.i);
        return [{ document: documents[documentIndex], documentIndex, exact: true, score: null, breakdown: null,
            snippets: candidates.slice(0, 2).map(item => snippet(index, item.i, 1)) }];
    }
    const supplied = relevanceScores || semanticScores;
    const raw = supplied || lexicalScores(index, query);
    const grouped = new Map();
    chunks.forEach((chunk, i) => {
        const value = raw[i];
        if (!Number.isFinite(value) || value <= 0 || (supplied && value < threshold)) return;
        // Fixed saturation preserves relevance differences across queries and avoids presenting probabilities.
        const relevance = supplied ? Math.max(0, Math.min(1, value)) : value / (value + 8);
        const matches = grouped.get(chunk.document) || [];
        matches.push({ chunk: i, relevance });
        grouped.set(chunk.document, matches);
    });
    const adjustment = Number.isFinite(penalty) ? Math.max(0, penalty) : DEFAULT_SHORTLIST_PENALTY;
    const results = [];
    for (const [documentIndex, matches] of grouped) {
        const document = documents[documentIndex];
        matches.sort((a, b) => b.relevance - a.relevance ||
            Number(originalAbstract(chunks[b.chunk])) - Number(originalAbstract(chunks[a.chunk])) || a.chunk - b.chunk);
        const relevance = matches[0].relevance;
        const { freshness, popularity, upvotes } = bonuses(document, Number(now));
        const shortlist = document.kind === 'shortlist' ? adjustment : 0;
        const breakdown = { relevance: 70 * relevance, freshness: 10 * freshness, popularity: 20 * popularity,
            shortlist, upvotes };
        const score = breakdown.relevance + breakdown.freshness + breakdown.popularity - shortlist;
        const seen = new Set();
        const snippets = matches.map(match => snippet(index, match.chunk, match.relevance)).filter(match => {
            if (seen.has(match.text)) return false;
            seen.add(match.text);
            return true;
        }).slice(0, 2);
        results.push({ document, documentIndex, exact: false, score, breakdown, snippets });
    }
    return results.sort((a, b) => b.score - a.score || b.breakdown.relevance - a.breakdown.relevance ||
        a.documentIndex - b.documentIndex).slice(0, limit);
}
