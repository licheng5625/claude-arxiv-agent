(async function() {
    const languageLinks = document.querySelectorAll('[data-language]');
    const language = document.documentElement.lang.startsWith('zh') ? 'zh' : 'en';
    languageLinks.forEach(link => {
        if (link.dataset.language === language) link.setAttribute('aria-current', 'page');
    });
    function updateLanguageLinks() {
        languageLinks.forEach(link => {
            link.href = '../' + link.dataset.language + '/' + location.search + location.hash;
        });
    }
    updateLanguageLinks();
    window.addEventListener('hashchange', updateLanguageLinks);

    const grid = document.getElementById('papersGrid');
    const dateNav = document.getElementById('dateNav');
    const shortlistEl = document.getElementById('shortlist');

    // Lazy-loading model: fetch the lightweight manifest up front, then pull one
    // day's shard (day/<date>.json) only when that date is viewed. The browser
    // never downloads the whole corpus, so the index can grow without bound.
    let manifest;
    try {
        const resp = await fetch('papers/manifest.json');
        manifest = await resp.json();
    } catch(e) {
        grid.innerHTML = '<div class="empty-state">No paper data yet. Waiting for next GitHub Actions run.</div>';
        return;
    }

    const dates = (manifest.dates || []).slice();
    if (!dates.length) {
        grid.innerHTML = '<div class="empty-state">No new papers today.</div>';
        return;
    }

    const RECENT_COUNT = 7;
    let currentDate = dates[0];

    // Per-date shard cache: date -> { papers, shortlist }
    const dayCache = new Map();
    async function loadDay(date) {
        if (dayCache.has(date)) return dayCache.get(date);
        let data = { papers: [], shortlist: [], rank_model: '', draw_model: '' };
        try {
            const resp = await fetch(`papers/day/${date}.json`);
            const json = await resp.json();
            data = { papers: json.papers || [], shortlist: json.shortlist || [], rank_model: json.rank_model || '', draw_model: json.draw_model || '' };
        } catch(e) { /* leave empty on failure */ }
        dayCache.set(date, data);
        return data;
    }

    // arxiv_id -> date, sanitized to match paperAnchor(), for resolving deep links
    // without loading every shard.
    const anchorToDate = {};
    Object.entries(manifest.locate || {}).forEach(([id, date]) => {
        anchorToDate['paper-' + String(id).replace(/[^a-zA-Z0-9.]/g, '-')] = date;
    });

    function fmtLabel(d) {
        // 2026-07-22 -> Jul 22
        const [y, m, day] = d.split('-');
        const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
        return `${months[parseInt(m, 10) - 1]} ${parseInt(day, 10)}`;
    }

    function buildNav() {
        dateNav.innerHTML = '';
        const idx = dates.indexOf(currentDate);
        const half = Math.floor(RECENT_COUNT / 2);

        // Sliding window centered on the current date
        let start = Math.max(0, Math.min(idx - half, dates.length - RECENT_COUNT));
        start = Math.max(0, start);
        const window = dates.slice(start, start + RECENT_COUNT);
        const inWindow = new Set(window);
        const older = dates.filter(d => !inWindow.has(d));

        // Prev arrow — moves left toward newer dates (list is newest-first)
        const prev = document.createElement('button');
        prev.className = 'nav-arrow';
        prev.textContent = '‹';
        prev.title = 'Newer';
        prev.disabled = idx <= 0;
        prev.onclick = () => filterByDate(dates[idx - 1]);
        dateNav.appendChild(prev);

        window.forEach(d => {
            const btn = document.createElement('button');
            btn.className = 'date-pill';
            btn.textContent = fmtLabel(d);
            btn.dataset.date = d;
            if (d === currentDate) btn.classList.add('active');
            btn.onclick = () => filterByDate(d);
            dateNav.appendChild(btn);
        });

        // Next arrow — moves right toward older dates
        const next = document.createElement('button');
        next.className = 'nav-arrow';
        next.textContent = '›';
        next.title = 'Older';
        next.disabled = idx >= dates.length - 1;
        next.onclick = () => filterByDate(dates[idx + 1]);
        dateNav.appendChild(next);

        // Dates outside the window collapsed into a styled dropdown button
        if (older.length) {
            const wrap = document.createElement('div');
            wrap.className = 'date-more-wrap';

            const trigger = document.createElement('button');
            trigger.className = 'date-more';
            trigger.textContent = `More (${older.length})`;
            const caret = document.createElement('span');
            caret.className = 'caret';
            caret.textContent = '▾';
            trigger.appendChild(caret);

            const menu = document.createElement('div');
            menu.className = 'date-more-menu';

            const groups = {};
            older.forEach(d => {
                const key = d.slice(0, 7); // YYYY-MM
                (groups[key] = groups[key] || []).push(d);
            });
            const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
            Object.keys(groups).sort().reverse().forEach(key => {
                const [y, m] = key.split('-');
                const label = document.createElement('div');
                label.className = 'date-more-group';
                label.textContent = `${months[parseInt(m, 10) - 1]} ${y}`;
                menu.appendChild(label);
                groups[key].forEach(d => {
                    const item = document.createElement('button');
                    item.className = 'date-more-item';
                    item.textContent = fmtLabel(d);
                    item.onclick = (e) => { e.stopPropagation(); filterByDate(d); };
                    menu.appendChild(item);
                });
            });

            trigger.onclick = (e) => {
                e.stopPropagation();
                wrap.classList.toggle('open');
            };
            document.addEventListener('click', () => wrap.classList.remove('open'));

            wrap.appendChild(trigger);
            wrap.appendChild(menu);
            dateNav.appendChild(wrap);
        }
    }

    async function filterByDate(date, updateHash = true) {
        currentDate = date;
        buildNav();
        grid.innerHTML = '<div class="empty-state">Loading…</div>';
        const day = await loadDay(date);
        if (currentDate !== date) return; // a newer navigation superseded this load
        renderGenModel(day.rank_model, day.draw_model);
        renderPapers(day.papers);
        renderShortlist(day.shortlist);
        if (updateHash) history.replaceState(null, '', location.pathname + location.search);
        updateLanguageLinks();
    }

    const genModelEl = document.getElementById('genModel');
    function renderGenModel(rankModel, drawModel) {
        if (!genModelEl) return;
        const parts = [];
        if (rankModel) parts.push(`rank by ${rankModel}`);
        if (drawModel) parts.push(`draw by ${drawModel}`);
        genModelEl.textContent = parts.join(' · ');
    }

    function renderShortlist(list) {
        if (!shortlistEl) return;
        if (!list.length) {
            shortlistEl.innerHTML = '';
            return;
        }
        const sorted = list.slice().sort((a, b) => (a.rank || 999) - (b.rank || 999));
        shortlistEl.innerHTML = `
            <details class="shortlist-box">
                <summary>
                    <span class="shortlist-title">📋 Also worth a glance</span>
                    <span class="shortlist-count">${sorted.length}</span>
                    <span class="shortlist-caret">▾</span>
                </summary>
                <ol class="shortlist-items">
                    ${sorted.map(p => `
                        <li class="shortlist-item">
                            <div class="shortlist-item-head">
                                <a href="${esc(p.abs_url)}" target="_blank" class="shortlist-item-title">${esc(p.title)}</a>
                                <span class="shortlist-links">
                                    <a href="${esc(p.abs_url)}" target="_blank">arXiv</a>
                                    <a href="${esc(p.pdf_url)}" target="_blank">PDF</a>
                                </span>
                            </div>
                            ${p.summary ? `<p class="shortlist-summary">${esc(p.summary)}</p>` : ''}
                            ${p.reason ? `<p class="shortlist-reason">⭐ ${esc(p.reason)}</p>` : ''}
                        </li>
                    `).join('')}
                </ol>
            </details>
        `;
    }

    function paperAnchor(p) {
        return 'paper-' + String(p.arxiv_id).replace(/[^a-zA-Z0-9.]/g, '-');
    }

    function renderPapers(list) {
        grid.innerHTML = list.map((p, i) => `
            <article class="paper-comic" id="${paperAnchor(p)}">
                <div class="comic-header" data-number="#${p.rank || i + 1}">
                    ${(typeof p.hf_upvotes === 'number' && p.hf_upvotes > 0) ? `<span class="hf-upvotes" title="Hugging Face community upvotes">🔥 ${p.hf_upvotes}</span>` : ''}
                    <h2>${esc(p.title)}</h2>
                    <p class="authors">${esc(p.authors.slice(0, 5).join(', '))}${p.authors.length > 5 ? ' et al.' : ''}</p>
                    ${p.reason ? `<p class="recommend-reason">⭐ ${esc(p.reason)}</p>` : ''}
                    <div class="categories">
                        ${p.categories.slice(0, 4).map(c => `<span class="cat-tag">${esc(c)}</span>`).join('')}
                    </div>
                </div>
                ${p.svg ? `<div class="comic-diagram">${p.svg}</div>` : ''}
                <div class="comic-body">
                    <div class="comic-panel panel-problem">
                        <h3>🎯 Problem</h3>
                        <p>${esc(p.comic?.problem || p.summary.slice(0, 150) + '...')}</p>
                    </div>
                    <div class="comic-panel panel-method">
                        <h3>🔧 Method</h3>
                        <p>${esc(p.comic?.method || 'See paper')}</p>
                    </div>
                    <div class="comic-panel panel-result">
                        <h3>📊 Results</h3>
                        <p>${esc(p.comic?.result || 'See paper')}</p>
                    </div>
                    <div class="comic-panel panel-takeaway">
                        <h3>💡 Takeaway</h3>
                        <p>${esc(p.comic?.takeaway || 'See paper')}</p>
                    </div>
                </div>
                <div class="comic-footer">
                    <a href="${esc(p.abs_url)}" target="_blank">arXiv</a>
                    <a href="${esc(p.pdf_url)}" target="_blank">PDF</a>
                    <button class="share-btn" data-anchor="${paperAnchor(p)}">🔗 Share</button>
                    <span class="date-badge">${esc(p.date)}</span>
                </div>
            </article>
        `).join('');

        grid.querySelectorAll('.share-btn').forEach(btn => {
            btn.onclick = () => {
                const url = location.origin + location.pathname + '#' + btn.dataset.anchor;
                const done = () => {
                    const old = btn.textContent;
                    btn.textContent = '✅ Copied';
                    setTimeout(() => { btn.textContent = old; }, 1500);
                };
                if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(url).then(done, () => prompt('Copy this link to share:', url));
                } else {
                    prompt('Copy this link to share:', url);
                }
            };
        });
    }

    function esc(s) {
        if (!s) return '';
        const el = document.createElement('span');
        el.textContent = s;
        return el.innerHTML;
    }

    async function openFromHash() {
        const hash = location.hash.replace(/^#/, '');
        if (!hash) return false;
        const date = anchorToDate[hash];
        if (!date) return false;
        await filterByDate(date, false);
        // Scroll to and highlight the card after it renders
        requestAnimationFrame(() => {
            const el = document.getElementById(hash);
            if (el) {
                el.scrollIntoView({ behavior: 'smooth', block: 'start' });
                el.classList.add('highlight');
                setTimeout(() => el.classList.remove('highlight'), 2000);
            }
        });
        return true;
    }

    window.addEventListener('hashchange', openFromHash);

    if (!(await openFromHash())) {
        filterByDate(dates[0]);
    }
})();
