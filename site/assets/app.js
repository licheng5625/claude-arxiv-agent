(async function() {
    const grid = document.getElementById('papersGrid');
    const dateNav = document.getElementById('dateNav');

    let papers = [];
    try {
        const resp = await fetch('papers/index.json');
        papers = await resp.json();
    } catch(e) {
        grid.innerHTML = '<div class="empty-state">暂无论文数据，等待下一次 GitHub Actions 运行。</div>';
        return;
    }

    if (!papers.length) {
        grid.innerHTML = '<div class="empty-state">今日无新论文。</div>';
        return;
    }

    const dates = [...new Set(papers.map(p => p.date))].sort().reverse();

    dates.forEach((d, i) => {
        const btn = document.createElement('button');
        btn.textContent = d;
        btn.dataset.date = d;
        if (i === 0) btn.classList.add('active');
        btn.onclick = () => filterByDate(d);
        dateNav.appendChild(btn);
    });

    function filterByDate(date) {
        document.querySelectorAll('.date-nav button').forEach(b => b.classList.remove('active'));
        document.querySelector(`[data-date="${date}"]`).classList.add('active');
        renderPapers(papers.filter(p => p.date === date));
    }

    function renderPapers(list) {
        grid.innerHTML = list.map((p, i) => `
            <article class="paper-comic">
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
                    <span class="date-badge">${esc(p.date)}</span>
                </div>
            </article>
        `).join('');
    }

    function esc(s) {
        if (!s) return '';
        const el = document.createElement('span');
        el.textContent = s;
        return el.innerHTML;
    }

    filterByDate(dates[0]);
})();
