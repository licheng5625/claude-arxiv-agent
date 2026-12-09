import { tokenize } from './search-core.mjs';

const EDITORIAL_ORDER = ['Editorial summary', 'Method', 'Takeaway', 'Problem', 'Result', 'Reason'];

export function selectDisplaySnippet(result, query, language) {
    if (language !== 'zh') return result.snippets[0] || null;

    // Choose display text independently of the original evidence used for ranking.
    const queryTerms = new Set(tokenize(query));
    const candidates = (result.document.passages || [])
        .filter(passage => passage.source === 'editorial' && passage.section !== 'Title' &&
            typeof passage.text === 'string' && /\p{Script=Han}/u.test(passage.text))
        .map(passage => {
            const terms = new Set(tokenize(passage.text));
            const matches = [...terms].filter(term => queryTerms.has(term)).length;
            const priority = EDITORIAL_ORDER.indexOf(passage.section);
            return { passage, score: matches / Math.sqrt(terms.size || 1),
                priority: priority < 0 ? EDITORIAL_ORDER.length : priority };
        });
    candidates.sort((a, b) => b.score - a.score || a.priority - b.priority);
    return candidates[0]?.passage || null;
}
