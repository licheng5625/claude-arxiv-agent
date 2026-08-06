(async function() {
    const grid = document.getElementById('papersGrid');
    const dateNav = document.getElementById('dateNav');
    const shortlistEl = document.getElementById('shortlist');

    let papers = [];
    try {
        const resp = await fetch('papers/index.json');
        papers = await resp.json();
    } catch(e) {
        grid.innerHTML = '<div class="empty-state">暂无论文数据，等待下一次 GitHub Actions 运行。</div>';
        return;
    }

    let shortlist = [];
    try {
        const resp = await fetch('papers/shortlist.json');
        shortlist = await resp.json();
    } catch(e) {
        shortlist = [];
    }
    if (!Array.isArray(shortlist)) shortlist = [];

    if (!papers.length) {
        grid.innerHTML = '<div class="empty-state">今日无新论文。</div>';
        return;
    }

    const dates = [...new Set(papers.map(p => p.date))].sort().reverse();
    const RECENT_COUNT = 7;
    let currentDate = dates[0];

    function fmtLabel(d) {
        // 2026-07-22 -> 7月22日
        const [y, m, day] = d.split('-');
        return `${parseInt(m, 10)}月${parseInt(day, 10)}日`;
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
        prev.title = '更新';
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
        next.title = '更早';
        next.disabled = idx >= dates.length - 1;
        next.onclick = () => filterByDate(dates[idx + 1]);
        dateNav.appendChild(next);

        // Dates outside the window collapsed into a styled dropdown button
        if (older.length) {
            const wrap = document.createElement('div');
            wrap.className = 'date-more-wrap';

            const trigger = document.createElement('button');
            trigger.className = 'date-more';
            trigger.textContent = `更多 (${older.length})`;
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
            Object.keys(groups).sort().reverse().forEach(key => {
                const [y, m] = key.split('-');
                const label = document.createElement('div');
                label.className = 'date-more-group';
                label.textContent = `${y}年${parseInt(m, 10)}月`;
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

    function filterByDate(date, updateHash = true) {
        currentDate = date;
        buildNav();
        renderPapers(papers.filter(p => p.date === date));
        renderShortlist(shortlist.filter(p => p.date === date));
        if (updateHash) history.replaceState(null, '', location.pathname + location.search);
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
                    <span class="shortlist-title">📋 也值得一看</span>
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
                        <h3>🎯 问题</h3>
                        <p>${esc(p.comic?.problem || p.summary.slice(0, 150) + '...')}</p>
                    </div>
                    <div class="comic-panel panel-method">
                        <h3>🔧 方法</h3>
                        <p>${esc(p.comic?.method || '详见论文')}</p>
                    </div>
                    <div class="comic-panel panel-result">
                        <h3>📊 结果</h3>
                        <p>${esc(p.comic?.result || '详见论文')}</p>
                    </div>
                    <div class="comic-panel panel-takeaway">
                        <h3>💡 要点</h3>
                        <p>${esc(p.comic?.takeaway || '详见论文')}</p>
                    </div>
                </div>
                <div class="comic-footer">
                    <a href="${esc(p.abs_url)}" target="_blank">arXiv</a>
                    <a href="${esc(p.pdf_url)}" target="_blank">PDF</a>
                    <button class="share-btn" data-anchor="${paperAnchor(p)}">🔗 分享</button>
                    <span class="date-badge">${esc(p.date)}</span>
                </div>
            </article>
        `).join('');

        grid.querySelectorAll('.share-btn').forEach(btn => {
            btn.onclick = () => {
                const url = location.origin + location.pathname + '#' + btn.dataset.anchor;
                const done = () => {
                    const old = btn.textContent;
                    btn.textContent = '✅ 已复制';
                    setTimeout(() => { btn.textContent = old; }, 1500);
                };
                if (navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(url).then(done, () => prompt('复制此链接分享：', url));
                } else {
                    prompt('复制此链接分享：', url);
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

    function openFromHash() {
        const hash = location.hash.replace(/^#/, '');
        if (!hash) return false;
        const target = papers.find(p => paperAnchor(p) === hash);
        if (!target) return false;
        filterByDate(target.date, false);
        // 等待卡片渲染后滚动并高亮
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

    if (!openFromHash()) {
        filterByDate(dates[0]);
    }
})();
