(() => {
  'use strict';

  const language = document.documentElement.lang.toLowerCase().startsWith('zh') ? 'zh' : 'en';
  const locale = language === 'zh' ? 'zh-CN' : 'en-US';
  const copy = language === 'zh' ? {
    pageTitle: 'Agent Papers · 每日阅读', skip: '跳至论文正文', tagline: '论文精选与图解',
    searchHeading: '搜索论文', searchPlaceholder: '搜索论文、主题或 arXiv ID', browse: '按日期浏览',
    browseLabel: '按日期浏览论文', older: '← 上一期', newer: '下一期 →', jump: '跳转日期',
    archiveLabel: '历史日报日期', selectMonth: '选择年月', previousMonth: '上一个有日报的月份',
    nextMonth: '下一个有日报的月份', weekdays: ['一', '二', '三', '四', '五', '六', '日'],
    latest: '最新', availableDates: '仅有日报的日期可选', loading: '正在载入日报…',
    loadError: '暂时无法载入此日期或论文。', retry: '重试', empty: '暂无已发布的日报。',
    selected: '精选', issueLabel: '论文精选', shortlisted: '也值得一看', shortlistCount: n => `${n} 篇候补`,
    problem: '问题', method: '方法', result: '结果', takeaway: '结论', original: 'arXiv 原文 ↗',
    share: '分享 ↗', shareLabel: title => `分享 ${title}`, copied: '已复制', copyStatus: '论文链接已复制',
    copyFailed: '无法自动复制，', permalink: '打开论文固定链接', authorsMore: ' 等',
    diagram: title => `${title} 方法图解`, heatTitle: 'Hugging Face 点赞数（最近同步数据）',
    heatLabel: votes => `Hugging Face 点赞数 ${votes}，打开论文页`, issueDate: date => `${date} 日报`,
  } : {
    pageTitle: 'Agent Papers · Daily reading', skip: 'Skip to papers', tagline: 'Selected papers, illustrated',
    searchHeading: 'Search papers', searchPlaceholder: 'Search papers, topics, or arXiv IDs', browse: 'Browse by date',
    browseLabel: 'Browse papers by date', older: '← Previous issue', newer: 'Next issue →', jump: 'Jump to date',
    archiveLabel: 'Issue archive', selectMonth: 'Select month', previousMonth: 'Previous month with issues',
    nextMonth: 'Next month with issues', weekdays: ['M', 'T', 'W', 'T', 'F', 'S', 'S'],
    latest: 'Latest', availableDates: 'Only published issue dates are available', loading: 'Loading issue…',
    loadError: 'This issue or paper could not be loaded.', retry: 'Retry', empty: 'No issues have been published yet.',
    selected: 'Selected', issueLabel: 'Selected papers', shortlisted: 'Also worth reading',
    shortlistCount: n => `${n} shortlisted papers`, problem: 'Problem', method: 'Method', result: 'Results',
    takeaway: 'Takeaway', original: 'arXiv ↗', share: 'Share ↗', shareLabel: title => `Share ${title}`,
    copied: 'Copied', copyStatus: 'Paper link copied', copyFailed: 'Copy unavailable. ',
    permalink: 'Open paper permalink', authorsMore: ' et al.', diagram: title => `Method diagram for ${title}`,
    heatTitle: 'Hugging Face upvotes (latest synchronized data)',
    heatLabel: votes => `${votes} Hugging Face upvotes. Open paper page`, issueDate: date => `Issue for ${date}`,
  };
  const $ = id => document.getElementById(id);
  const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, character => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[character]));
  const pad = value => String(value).padStart(2, '0');
  const paperAnchor = paper => 'paper-' + String(paper.arxiv_id).replace(/[^a-zA-Z0-9.]/g, '-');
  const archiveRoot = new URL('./', location.href);
  const issues = new Map();
  const dayRequests = new Map();
  const anchorDates = new Map();
  let archivePromise;
  let archiveDates = [];
  let currentDate = '';
  let calendarMonth = '';
  let navigation = 0;
  let renderNumber = 0;
  let searching = false;
  let browsingY = 0;
  let retryNavigation;

  document.title = copy.pageTitle;
  document.querySelectorAll('[data-copy]').forEach(element => {
    element.textContent = copy[element.dataset.copy];
  });
  $('paperSearchQuery').placeholder = copy.searchPlaceholder;
  $('timeline').setAttribute('aria-label', copy.browseLabel);
  $('archivePanel').setAttribute('aria-label', copy.archiveLabel);
  $('previousMonth').setAttribute('aria-label', copy.previousMonth);
  $('nextMonth').setAttribute('aria-label', copy.nextMonth);
  $('calendarWeekdays').innerHTML = copy.weekdays.map(day => `<span>${day}</span>`).join('');

  function validDate(date) {
    if (typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return false;
    const parsed = new Date(`${date}T12:00:00Z`);
    return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === date;
  }

  function safeArxivURL(value, paper, type) {
    try {
      const url = new URL(value);
      if (url.protocol === 'https:' && url.hostname === 'arxiv.org' && !url.username && !url.password) return url.href;
    } catch { /* Fall back to a URL constructed from the paper identifier. */ }
    return `https://arxiv.org/${type}/${encodeURIComponent(String(paper.arxiv_id ?? ''))}`;
  }

  function figureRatio(paper) {
    const box = String(paper.svg || '').match(/viewBox=["']([^"']+)["']/i)?.[1]
      .trim().split(/[ ,]+/).map(Number);
    return box?.length === 4 && box.every(Number.isFinite) && box[2] > 0 && box[3] > 0
      ? `${box[2]} / ${box[3]}` : '800 / 520';
  }

  function renderNotes(paper) {
    return ['problem', 'method', 'result', 'takeaway'].filter(key => paper.comic?.[key])
      .map(key => `<section class="note ${key}"><h4>${copy[key]}</h4><p>${escapeHTML(paper.comic[key])}</p></section>`).join('');
  }

  function metadata(paper) {
    const authors = Array.isArray(paper.authors) ? paper.authors : [];
    const authorNames = authors.slice(0, 4).join(', ') + (authors.length > 4 ? copy.authorsMore : '');
    const categories = Array.isArray(paper.categories) ? paper.categories.join(' · ') : '';
    return [authorNames, categories].filter(Boolean).join(' · ');
  }

  function modelCredit(issue) {
    return [issue.rank_model && `rank by ${issue.rank_model}`, issue.draw_model && `draw by ${issue.draw_model}`]
      .filter(Boolean).join(' · ');
  }

  function hfHeat(paper) {
    if (!Number.isInteger(paper.hf_upvotes) || paper.hf_upvotes < 0) return '';
    const id = String(paper.arxiv_id).trim().replace(/v\d+$/i, '');
    const votes = paper.hf_upvotes.toLocaleString('en-US');
    return `<a class="hf-heat" href="https://huggingface.co/papers/${encodeURIComponent(id)}" target="_blank" rel="noopener noreferrer" title="${copy.heatTitle}" aria-label="${copy.heatLabel(votes)}"><svg class="hf-flame" viewBox="0 0 20 24" aria-hidden="true"><path d="M11 2c.8 4.5-5.5 6.8-5.5 11.2-1-1.2-1.4-2.7-1.2-4.2C1.7 12 1 14.2 1.7 17.4a8.5 8.5 0 0 0 16.6 0C19.6 12 15.8 5.8 11 2Z"/><path d="M10.6 13c.2 2.3-2.4 3.5-2.4 5.3a2.7 2.7 0 0 0 5.4 0c.1-1.9-1.3-3.8-3-5.3Z" fill="#f5e9d7" stroke="none"/></svg><span>${votes}</span></a>`;
  }

  function shareButton(paper) {
    return `<button class="share-paper" type="button" data-share="${paperAnchor(paper)}" aria-label="${escapeHTML(copy.shareLabel(paper.title || paper.arxiv_id))}">${copy.share}</button><span class="share-status" role="status"></span>`;
  }

  function renderPaper(paper, index) {
    const eager = renderNumber++ < 2;
    const svg = typeof paper.svg === 'string' ? paper.svg : '';
    return `<article class="paper" id="${paperAnchor(paper)}">
      <div class="paper-topline"><div class="paper-kicker"><span class="paper-index">${copy.selected} ${pad(index + 1)} <span>/</span> ${escapeHTML(paper.arxiv_id)}</span></div>
      <div class="paper-links">${hfHeat(paper)}<a href="${escapeHTML(safeArxivURL(paper.abs_url, paper, 'abs'))}" target="_blank" rel="noopener noreferrer">${copy.original}</a>${paper.pdf_url ? `<a href="${escapeHTML(safeArxivURL(paper.pdf_url, paper, 'pdf'))}" target="_blank" rel="noopener noreferrer">PDF ↗</a>` : ''}${shareButton(paper)}</div></div>
      <h3>${escapeHTML(paper.title)}</h3>${paper.reason ? `<p class="paper-reason">${escapeHTML(paper.reason)}</p>` : ''}<div class="paper-meta">${escapeHTML(metadata(paper))}</div>
      <div class="paper-content ${svg ? '' : 'no-diagram'}">${svg ? `<figure class="method-figure"><div class="diagram-surface"><img style="aspect-ratio:${figureRatio(paper)}" loading="${eager ? 'eager' : 'lazy'}" src="data:image/svg+xml;charset=utf-8,${escapeHTML(encodeURIComponent(svg))}" alt="${escapeHTML(copy.diagram(paper.title || paper.arxiv_id))}"></div></figure>` : ''}<div class="notes">${renderNotes(paper)}</div></div>
    </article>`;
  }

  function renderShortlist(list) {
    if (!list.length) return '';
    return `<section class="shortlist"><div class="shortlist-title"><h3>${copy.shortlisted}</h3><span>${copy.shortlistCount(list.length)}</span></div><ol class="shortlist-list">${list.map((paper, index) => `<li class="shortlist-item" id="${paperAnchor(paper)}"><h4><span>${pad(index + 1)}</span><a href="${escapeHTML(safeArxivURL(paper.abs_url, paper, 'abs'))}" target="_blank" rel="noopener noreferrer">${escapeHTML(paper.title)}</a></h4><p>${escapeHTML(paper.summary || paper.reason)}</p><div class="shortlist-meta">${hfHeat(paper)}<a href="${escapeHTML(safeArxivURL(paper.abs_url, paper, 'abs'))}" target="_blank" rel="noopener noreferrer">${escapeHTML(paper.arxiv_id)} ↗</a></div></li>`).join('')}</ol></section>`;
  }

  function loadManifest() {
    archivePromise ||= fetch(new URL('papers/manifest.json', archiveRoot))
      .then(response => {
        if (!response.ok) throw new Error('Archive unavailable');
        return response.json();
      }).then(manifest => {
        if (!Array.isArray(manifest.dates) || !manifest.locate || typeof manifest.locate !== 'object') throw new Error('Invalid archive');
        archiveDates = [...new Set(manifest.dates.filter(validDate))].sort().reverse();
        for (const [id, date] of Object.entries(manifest.locate)) {
          if (validDate(date) && archiveDates.includes(date)) anchorDates.set(paperAnchor({ arxiv_id: id }), date);
        }
        $('archiveToggle').disabled = !archiveDates.length;
        renderTimeline();
        return manifest;
      }).catch(error => {
        archivePromise = undefined;
        throw error;
      });
    return archivePromise;
  }

  function loadIssue(date) {
    if (issues.has(date)) return Promise.resolve(issues.get(date));
    if (!validDate(date) || !archiveDates.includes(date)) return Promise.reject(new Error('Invalid issue date'));
    if (!dayRequests.has(date)) {
      const request = fetch(new URL(`papers/day/${date}.json`, archiveRoot))
        .then(response => {
          if (!response.ok) throw new Error('Issue unavailable');
          return response.json();
        }).then(issue => {
          if (issue.date !== date || !Array.isArray(issue.papers) || !Array.isArray(issue.shortlist)) throw new Error('Invalid issue');
          const validPaper = paper => paper && typeof paper === 'object' && typeof paper.arxiv_id === 'string';
          issue.papers = issue.papers.filter(validPaper);
          const selected = new Set(issue.papers.map(paperAnchor));
          issue.shortlist = issue.shortlist.filter(paper => validPaper(paper) && !selected.has(paperAnchor(paper)));
          issues.set(date, issue);
          for (const paper of [...issue.papers, ...issue.shortlist]) {
            const anchor = paperAnchor(paper);
            if (!anchorDates.has(anchor)) anchorDates.set(anchor, date);
          }
          return issue;
        }).finally(() => dayRequests.delete(date));
      dayRequests.set(date, request);
    }
    return dayRequests.get(date);
  }

  function renderTimeline() {
    const recent = archiveDates.slice(0, 3);
    if (currentDate && !recent.includes(currentDate)) recent.push(currentDate);
    $('recentDates').innerHTML = recent.map(date => {
      const label = language === 'zh' ? `${Number(date.slice(5, 7))} 月 ${Number(date.slice(8))} 日`
        : new Date(`${date}T12:00:00Z`).toLocaleDateString(locale, { month: 'short', day: 'numeric', timeZone: 'UTC' });
      return `<a class="date-link" href="#issue-${date}" data-date="${date}" ${date === currentDate ? 'aria-current="date"' : ''}>${label}${date === archiveDates[0] ? `<span>${copy.latest}</span>` : ''}</a>`;
    }).join('');
    const index = archiveDates.indexOf(currentDate);
    for (const [id, date] of [['olderIssue', index >= 0 ? archiveDates[index + 1] : undefined], ['newerIssue', index > 0 ? archiveDates[index - 1] : undefined]]) {
      const button = $(id);
      button.disabled = !date;
      if (date) { button.dataset.date = date; button.title = date; }
      else { delete button.dataset.date; button.removeAttribute('title'); }
    }
  }

  function archiveMonths() {
    return [...new Set(archiveDates.map(date => date.slice(0, 7)))].sort();
  }

  function renderCalendar() {
    const months = archiveMonths();
    if (!months.length) return;
    if (!months.includes(calendarMonth)) calendarMonth = (currentDate || archiveDates[0]).slice(0, 7);
    $('archiveMonth').innerHTML = months.map(month => {
      const label = language === 'zh' ? `${month.slice(0, 4)} 年 ${Number(month.slice(5))} 月`
        : new Date(`${month}-01T12:00:00Z`).toLocaleDateString(locale, { month: 'long', year: 'numeric', timeZone: 'UTC' });
      return `<option value="${month}" ${month === calendarMonth ? 'selected' : ''}>${label}</option>`;
    }).join('');
    const index = months.indexOf(calendarMonth);
    $('previousMonth').disabled = index <= 0;
    $('nextMonth').disabled = index >= months.length - 1;
    const [year, month] = calendarMonth.split('-').map(Number);
    const offset = (new Date(Date.UTC(year, month - 1, 1)).getUTCDay() + 6) % 7;
    const total = new Date(Date.UTC(year, month, 0)).getUTCDate();
    const available = new Set(archiveDates);
    $('archiveDays').innerHTML = '<span aria-hidden="true"></span>'.repeat(offset) + Array.from({ length: total }, (_, index) => {
      const day = index + 1;
      const date = `${calendarMonth}-${pad(day)}`;
      return available.has(date) ? `<a class="calendar-day" href="#issue-${date}" data-archive-date="${date}" aria-label="${copy.issueDate(date)}" ${date === currentDate ? 'aria-current="date"' : ''}>${day}</a>`
        : `<span class="calendar-day unavailable" aria-hidden="true">${day}</span>`;
    }).join('');
    $('archiveStatus').textContent = copy.availableDates;
  }

  function closeArchive(restoreFocus = true) {
    const wasOpen = !$('archivePanel').hidden;
    $('archivePanel').hidden = true;
    $('archiveToggle').setAttribute('aria-expanded', 'false');
    if (wasOpen && restoreFocus) $('archiveToggle').focus({ preventScroll: true });
  }

  function setNavigationStatus(message = '', retry = null) {
    const status = $('navigationStatus');
    status.textContent = message;
    status.hidden = !message;
    retryNavigation = retry;
    if (retry) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'navigation-retry';
      button.textContent = copy.retry;
      button.addEventListener('click', () => retryNavigation?.());
      status.append(button);
    }
    $('content').setAttribute('aria-busy', message === copy.loading ? 'true' : 'false');
  }

  function showIssue(issue) {
    currentDate = issue.date;
    renderNumber = 0;
    const weekday = new Date(`${issue.date}T12:00:00Z`).toLocaleDateString(locale, { weekday: 'long', timeZone: 'UTC' });
    $('content').innerHTML = `<section class="issue" id="issue-${issue.date}" data-issue="${issue.date}"><header class="issue-heading"><h2><time datetime="${issue.date}">${issue.date.slice(5).replace('-', ' / ')}</time></h2><p>${weekday} · ${copy.issueLabel}</p><span class="issue-credit">${escapeHTML(modelCredit(issue))}</span></header>${issue.papers.map(renderPaper).join('')}${renderShortlist(issue.shortlist)}</section>`;
    renderTimeline();
  }

  async function navigateToTarget(anchor = '', updateURL = false) {
    const issueDate = anchor.match(/^issue-(\d{4}-\d{2}-\d{2})$/)?.[1];
    const isPaper = /^paper-[a-zA-Z0-9.-]+$/.test(anchor);
    if (anchor && !issueDate && !isPaper) return;
    // Invalidate search before obtaining the navigation token; search cleanup can emit state events.
    window.dispatchEvent(new Event('paper-navigation'));
    searching = false;
    $('dateNavigation').hidden = false;
    $('content').hidden = false;
    const request = ++navigation;
    closeArchive(false);
    setNavigationStatus(copy.loading);
    try {
      await loadManifest();
      if (request !== navigation) return;
      if (!archiveDates.length) {
        $('content').innerHTML = `<p class="empty">${copy.empty}</p>`;
        setNavigationStatus();
        return;
      }
      const date = issueDate || (isPaper ? anchorDates.get(anchor) : archiveDates[0]);
      if (!date || !archiveDates.includes(date)) throw new Error('Issue unavailable');
      const issue = await loadIssue(date);
      if (request !== navigation) return;
      if (isPaper && ![...issue.papers, ...issue.shortlist].some(paper => paperAnchor(paper) === anchor)) throw new Error('Paper unavailable');
      showIssue(issue);
      setNavigationStatus();
      if (updateURL && location.hash !== '#' + anchor) history.pushState(null, '', '#' + anchor);
      requestAnimationFrame(() => {
        if (request !== navigation || searching) return;
        if (isPaper) $(anchor)?.scrollIntoView({ block: 'start', behavior: 'instant' });
        else window.scrollTo({ top: 0, behavior: 'instant' });
      });
    } catch {
      if (request === navigation) setNavigationStatus(copy.loadError, () => navigateToTarget(anchor, updateURL));
    }
  }

  $('timeline').addEventListener('click', event => {
    const link = event.target.closest('[data-date]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    navigateToTarget('issue-' + link.dataset.date, true);
  });
  $('archiveToggle').addEventListener('click', () => {
    if (!$('archivePanel').hidden) { closeArchive(); return; }
    calendarMonth = (currentDate || archiveDates[0]).slice(0, 7);
    renderCalendar();
    $('archivePanel').hidden = false;
    $('archiveToggle').setAttribute('aria-expanded', 'true');
    $('archiveMonth').focus({ preventScroll: true });
  });
  $('archiveMonth').addEventListener('change', event => {
    calendarMonth = event.target.value;
    renderCalendar();
  });
  for (const [id, delta] of [['previousMonth', -1], ['nextMonth', 1]]) {
    $(id).addEventListener('click', () => {
      const months = archiveMonths();
      const month = months[months.indexOf(calendarMonth) + delta];
      if (month) { calendarMonth = month; renderCalendar(); }
    });
  }
  $('archiveDays').addEventListener('click', event => {
    const link = event.target.closest('[data-archive-date]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    navigateToTarget('issue-' + link.dataset.archiveDate, true);
  });
  document.addEventListener('pointerdown', event => {
    if (!$('dateNavigation').contains(event.target)) closeArchive(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !$('archivePanel').hidden) {
      closeArchive();
      event.preventDefault();
    } else if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey
      && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName) && !document.activeElement.isContentEditable) {
      event.preventDefault();
      $('paperSearchQuery').focus({ preventScroll: true });
    }
  });

  $('paperSearchQuery').addEventListener('input', () => {
    // A keystroke cancels pending navigation immediately, before search debounce completes.
    ++navigation;
    setNavigationStatus();
    closeArchive(false);
  });
  window.addEventListener('paper-search-state', event => {
    const active = Boolean(event.detail?.active);
    if (active) {
      if (!searching) browsingY = window.scrollY;
      ++navigation;
      setNavigationStatus();
      closeArchive(false);
    }
    const wasSearching = searching;
    searching = active;
    $('dateNavigation').hidden = active;
    $('content').hidden = active;
    if (!active && wasSearching && !currentDate) {
      const request = navigation;
      requestAnimationFrame(() => {
        if (!searching && !currentDate && request === navigation) navigateToTarget(location.hash.slice(1));
      });
      return;
    }
    if (!active && wasSearching && event.detail?.restoreScroll) {
      const request = navigation;
      requestAnimationFrame(() => {
        if (!searching && request === navigation) window.scrollTo({ top: browsingY, behavior: 'instant' });
      });
    }
  });

  $('content').addEventListener('click', async event => {
    const button = event.target.closest('[data-share]');
    if (!button) return;
    const url = new URL(location.href);
    url.search = '';
    url.hash = button.dataset.share;
    const status = button.nextElementSibling;
    status.replaceChildren();
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(url.href);
      button.textContent = copy.copied;
      status.textContent = copy.copyStatus;
      setTimeout(() => {
        if (button.isConnected) { button.textContent = copy.share; status.textContent = ''; }
      }, 2200);
    } catch {
      const link = document.createElement('a');
      link.href = url.href;
      link.textContent = copy.permalink;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      status.append(copy.copyFailed, link);
    }
  });
  window.addEventListener('hashchange', () => navigateToTarget(location.hash.slice(1)));
  navigateToTarget(location.hash.slice(1));
})();
