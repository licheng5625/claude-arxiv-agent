import { MODEL, RERANKER, TRANSFORMERS_VERSION } from './model-config.mjs';

let encoderPromise;
let rerankerPromise;
let vectorsPromise;
let libraryPromise;
let latestRequest = 0;
const progress = event => {
    if (['initiate', 'done'].includes(event.status)) postMessage({ type: 'progress', stage: 'model', file: event.file });
};
async function library() {
    libraryPromise ||= import(`https://cdn.jsdelivr.net/npm/@huggingface/transformers@${TRANSFORMERS_VERSION}/dist/transformers.min.js`)
        .then(api => {
            api.env.allowLocalModels = false;
            api.env.backends.onnx.wasm.numThreads = 1;
            return api;
        }).catch(error => { libraryPromise = null; throw error; });
    return libraryPromise;
}
async function encoder() {
    encoderPromise ||= library().then(api => api.pipeline('feature-extraction', MODEL.id, {
        revision: MODEL.revision, dtype: MODEL.dtype, device: 'wasm', progress_callback: progress,
    })).catch(error => { encoderPromise = null; throw error; });
    return encoderPromise;
}
async function reranker() {
    rerankerPromise ||= library().then(async api => {
        const options = { revision: RERANKER.revision, progress_callback: progress };
        const tokenizer = await api.AutoTokenizer.from_pretrained(RERANKER.id, options);
        const model = await api.AutoModelForSequenceClassification.from_pretrained(RERANKER.id, {
            ...options, dtype: RERANKER.dtype, device: 'wasm',
        });
        return { tokenizer, model };
    }).catch(error => { rerankerPromise = null; throw error; });
    return rerankerPromise;
}
async function get(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`Search asset HTTP ${response.status}`);
    return response;
}
async function sha256(bytes) {
    const hash = await crypto.subtle.digest('SHA-256', bytes);
    return Array.from(new Uint8Array(hash), value => value.toString(16).padStart(2, '0')).join('');
}
async function vectors(corpusHash, rows) {
    vectorsPromise ||= (async () => {
        const manifest = await (await get(new URL('vectors.json', import.meta.url))).json();
        if (JSON.stringify(manifest.model) !== JSON.stringify(MODEL) || manifest.dimensions !== MODEL.dimensions ||
            !/^vectors-[a-f0-9]{16}\.f32$/.test(manifest.file)) throw new Error('Search encoder mismatch');
        const bytes = await (await get(new URL(manifest.file, import.meta.url))).arrayBuffer();
        if (bytes.byteLength !== manifest.rows * MODEL.dimensions * 4 || await sha256(bytes) !== manifest.sha256) {
            throw new Error('Invalid search vectors');
        }
        return { manifest, values: new Float32Array(bytes) };
    })().catch(error => { vectorsPromise = null; throw error; });
    const result = await vectorsPromise;
    if (result.manifest.corpus_sha256 !== corpusHash || result.manifest.rows !== rows) {
        vectorsPromise = null;
        throw new Error('Search data changed. Reload the page.');
    }
    return result.values;
}

async function run(message) {
    const { type, id, language } = message;
    if (type === 'warmup' || type === 'init') {
        await encoder();
        if (language === 'zh') {
            try { await reranker(); }
            catch { /* Preserve the available encoder; query-time reranking can retry. */ }
        }
        postMessage({ type: 'ready', id });
        return;
    }
    if (type !== 'search') return;
    latestRequest = id;
    const { query, chunks, documents = [], corpusHash, lexical = [] } = message;
    if (typeof query !== 'string' || query.length > 500 || !Array.isArray(chunks)) throw new Error('Invalid search request');
    const values = await vectors(corpusHash, chunks.length);
    const embed = await encoder();
    const tensor = await embed('query: ' + query, {
        pooling: MODEL.pooling, normalize: true, truncation: true, max_length: MODEL.maxLength,
    });
    if (latestRequest !== id) return;
    const cosine = new Float32Array(chunks.length);
    for (let i = 0; i < chunks.length; i++) {
        let score = 0;
        for (let j = 0; j < MODEL.dimensions; j++) score += values[i * MODEL.dimensions + j] * tensor.data[j];
        cosine[i] = score;
    }
    const dense = Array.from(cosine.keys()).sort((a, b) => cosine[b] - cosine[a]).slice(0, 50);
    if (language === 'en' && (!dense.length || cosine[dense[0]] < 0.83)) {
        const scores = new Float32Array(chunks.length);
        postMessage({ type: 'results', id, scores, mode: 'semantic' }, [scores.buffer]);
        return;
    }
    const fused = new Map();
    for (const ranking of [dense, lexical.slice(0, 50)]) ranking.forEach((chunk, rank) => {
        if (chunks[chunk]) fused.set(chunk, (fused.get(chunk) || 0) + 1 / (60 + rank + 1));
    });
    const counts = new Map();
    const candidates = [...fused.keys()].sort((a, b) => fused.get(b) - fused.get(a)).filter(index => {
        const doc = chunks[index].document;
        const count = counts.get(doc) || 0;
        counts.set(doc, count + 1);
        return count < 2;
    }).slice(0, language === 'zh' ? 20 : 40);
    const scores = new Float32Array(chunks.length);
    let mode = 'semantic';
    // E5 cosine scores cluster above zero; use a fixed mapping, not query-local extrema.
    candidates.forEach(index => { scores[index] = Math.max(0, Math.min(1, (cosine[index] - 0.80) / 0.10)); });
    if (language === 'zh') {
        try {
            const { tokenizer, model } = await reranker();
            scores.fill(0);
            const paperCandidates = [...new Set(candidates.map(index => chunks[index].document))];
            for (const documentIndex of paperCandidates) {
                if (latestRequest !== id) return;
                const paper = documents[documentIndex];
                if (!paper) throw new Error('Missing paper metadata');
                const abstract = paper.passages.filter(passage => passage.source === 'arxiv' && passage.section === 'Abstract')
                    .map(passage => passage.text).join(' ');
                const matches = candidates.filter(index => chunks[index].document === documentIndex);
                const evidence = abstract ? (paper.original_title || paper.title) + '\n' + abstract : chunks[matches[0]].text;
                const sourceChunks = chunks.map((chunk, index) => ({chunk, index}))
                    .filter(item => item.chunk.document === documentIndex && item.chunk.source === 'arxiv' && item.chunk.section === 'Abstract')
                    .sort((a, b) => cosine[b.index] - cosine[a.index]).slice(0, 2);
                const length = tokenizer(query, { text_pair: evidence, truncation: false }).input_ids.dims.at(-1);
                // Long abstracts must retain the retrieved evidence, even when it occurs near the end.
                const inputs = length > 512 && sourceChunks.length
                    ? sourceChunks.map(item => ({ text: item.chunk.text, indices: [item.index] }))
                    : [{ text: evidence, indices: sourceChunks.length ? sourceChunks.map(item => item.index) : matches }];
                for (const input of inputs) {
                    if (latestRequest !== id) return;
                    const output = await model(tokenizer(query, { text_pair: input.text, truncation: true, max_length: 512 }));
                    // Raw cross-encoder logits are not probabilities; use a fixed ranking scale.
                    const relevance = 1 / (1 + Math.exp(-(output.logits.data[0] + 3) / 2));
                    for (const index of input.indices) scores[index] = relevance;
                }
            }
            mode = 'reranked';
        } catch (error) {
            scores.fill(0);
            candidates.forEach(index => { scores[index] = Math.max(0, Math.min(1, (cosine[index] - 0.80) / 0.10)); });
            mode = 'semantic-fallback';
        }
    }
    if (latestRequest === id) postMessage({ type: 'results', id, scores, mode }, [scores.buffer]);
}

self.onmessage = event => {
    run(event.data).catch(error => postMessage({ type: 'error', id: event.data.id, message: String(error.message || error) }));
};
