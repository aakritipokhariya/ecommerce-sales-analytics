/* E-Commerce Customer & Sales Analytics: shared dashboard code.
   Used by dashboard/index.html (static page for GitHub Pages) and by the Claude dashboard.
   Needs d3 v7 on the page. Exposes window.SD. */
(function () {
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const FALLBACK = ['#2E5EAA', '#E07B39', '#3A9D7A', '#8E5BB5', '#C9A227'];
  const css = (name, fallback) => `var(${name}, ${fallback})`;
  const BAD = css('--cds-chart-status-critical', '#C0392B');
  const AXIS_TEXT = css('--cds-text-secondary', '#666');
  const GRID = css('--cds-chart-grid', '#e6e6e6');

  // ---------------------------------------------------------------- formatting
  function money(v) {
    const a = Math.abs(v), s = v < 0 ? '-' : '';
    if (a >= 1e6) return `${s}$${(a / 1e6).toFixed(2)}M`;
    if (a >= 1e4) return `${s}$${Math.round(a / 1e3)}K`;
    if (a >= 1e3) return `${s}$${(a / 1e3).toFixed(1)}K`;
    return `${s}$${Math.round(a)}`;
  }
  const money2 = d3.format('$,.2f');
  const int = d3.format(',');
  const pct = (v) => `${(v * 100).toFixed(1)}%`;

  // ---------------------------------------------------------------- data
  /** Turn rows (CSV text or numbers) into typed rows. */
  function prepare(rows) {
    return rows.map((r) => {
      const date = String(r.order_date).slice(0, 10);
      return {
        date, year: +date.slice(0, 4), month: +date.slice(5, 7), ym: date.slice(0, 7),
        order_id: r.order_id, customer: r.customer_name, city: r.city_state, region: r.region,
        segment: r.segment, category: r.category, sub_category: r.sub_category,
        quantity: +r.quantity, sales: +r.sales, discount: +r.discount, profit: +r.profit,
        returned: +r.is_returned,
      };
    });
  }

  /** Decode dashboard/data.js (dictionary-encoded columns) into row objects. */
  function decode(p) {
    const rows = new Array(p.n);
    const names = Object.keys(p.cols);
    for (let i = 0; i < p.n; i++) {
      const r = {};
      for (const c of names) r[c] = p.dicts[c] ? p.dicts[c][p.cols[c][i]] : p.cols[c][i];
      rows[i] = r;
    }
    return rows;
  }

  const EMPTY_FILTERS = { year: '', month: '', city: '', category: '', customer: '' };

  function applyFilters(rows, f) {
    return rows.filter((r) =>
      (!f.year || r.year === +f.year) &&
      (!f.month || r.month === +f.month) &&
      (!f.city || r.city === f.city) &&
      (!f.category || r.category === f.category) &&
      (!f.customer || r.customer === f.customer));
  }

  /** Same definitions as src/kpis.py */
  function kpis(rows) {
    const orders = new Set(), customers = new Set(), returned = new Set();
    let revenue = 0, profit = 0, units = 0;
    for (const r of rows) {
      revenue += r.sales; profit += r.profit; units += r.quantity;
      orders.add(r.order_id); customers.add(r.customer);
      if (r.returned) returned.add(r.order_id);
    }
    const n = orders.size;
    return {
      revenue, profit, units, orders: n, customers: customers.size, returned: returned.size,
      margin: revenue ? profit / revenue : 0, aov: n ? revenue / n : 0, returnRate: n ? returned.size / n : 0,
    };
  }

  function sumBy(rows, key) {
    return d3.rollups(rows, (v) => ({
      revenue: d3.sum(v, (d) => d.sales), profit: d3.sum(v, (d) => d.profit),
      orders: new Set(v.map((d) => d.order_id)).size,
      returned: new Set(v.filter((d) => d.returned).map((d) => d.order_id)).size,
    }), key).map(([k, v]) => ({ key: k, ...v, margin: v.revenue ? v.profit / v.revenue : 0,
      returnRate: v.orders ? v.returned / v.orders : 0 }));
  }

  function describeFilters(f) {
    const parts = [];
    if (f.customer) parts.push(f.customer);
    if (f.category) parts.push(f.category);
    if (f.city) parts.push(f.city);
    if (f.month) parts.push(MONTHS[f.month - 1]);
    parts.push(f.year ? f.year : '2014–2017');
    return parts.join(' · ');
  }

  // ---------------------------------------------------------------- small DOM helpers
  function clear(el) { while (el.firstChild) el.removeChild(el.firstChild); }
  function message(el, text) {
    clear(el);
    const p = document.createElement('p');
    p.className = 'sd-empty';
    p.textContent = text;
    el.appendChild(p);
  }
  function tooltip(el) {
    el.style.position = 'relative';
    const t = document.createElement('div');
    t.className = 'sd-tip';
    t.hidden = true;
    el.appendChild(t);
    return {
      show(lines, x, y) {
        clear(t);
        lines.forEach((l, i) => {
          const d = document.createElement('div');
          d.textContent = l;
          if (i === 0) d.className = 'sd-tip-title';
          t.appendChild(d);
        });
        t.hidden = false;
        const w = el.clientWidth, tw = t.offsetWidth;
        t.style.left = `${Math.max(0, Math.min(x + 12, w - tw))}px`;
        t.style.top = `${Math.max(0, y - 10)}px`;
      },
      hide() { t.hidden = true; },
    };
  }
  function styleAxis(g) {
    g.selectAll('text').style('fill', AXIS_TEXT).style('font-size', '11px');
    g.selectAll('line,path').style('stroke', css('--cds-chart-axis', '#ccc'));
  }

  // ---------------------------------------------------------------- drawings
  function drawSentence(el, rows, all, f) {
    const k = kpis(rows);
    if (!rows.length) { el.textContent = 'No orders match these filters.'; return; }
    let txt = `${describeFilters(f)}: ${money(k.revenue)} revenue at a ${pct(k.margin)} margin from ${int(k.orders)} order${k.orders === 1 ? '' : 's'}.`;
    if (f.year && +f.year > 2014) {
      const prev = kpis(applyFilters(all, { ...f, year: String(+f.year - 1) }));
      if (prev.revenue) {
        const ch = k.revenue / prev.revenue - 1;
        txt += ` Revenue is ${ch >= 0 ? 'up' : 'down'} ${pct(Math.abs(ch))} on ${+f.year - 1}.`;
      }
    }
    el.textContent = txt;
  }

  /** Fill one KPI value. name: revenue|profit|margin|orders|customers|aov|returnRate */
  function drawKpi(el, rows, name) {
    const k = kpis(rows);
    const fmt = { revenue: money, profit: money, margin: pct, orders: int, customers: int,
      aov: money2, returnRate: pct }[name];
    el.textContent = rows.length ? fmt(k[name]) : '—';
    el.style.color = name === 'profit' && k.profit < 0 ? BAD : '';
  }

  /** Change vs the same filters one year earlier (only when a year is chosen). */
  function drawKpiChange(el, rows, all, f, name, goodWhenUp = true) {
    if (!f.year || +f.year <= 2014 || !rows.length) { el.textContent = ''; return; }
    const prev = kpis(applyFilters(all, { ...f, year: String(+f.year - 1) }));
    const now = kpis(rows);
    if (!prev[name]) { el.textContent = ''; return; }
    const isRate = name === 'margin' || name === 'returnRate';
    const diff = isRate ? now[name] - prev[name] : now[name] / prev[name] - 1;
    const up = diff >= 0;
    el.textContent = `${up ? '▲' : '▼'} ${isRate ? `${(Math.abs(diff) * 100).toFixed(1)} pts` : pct(Math.abs(diff))} vs ${+f.year - 1}`;
    el.style.color = (up === goodWhenUp) ? css('--color-ok', '#2E7D32') : css('--color-bad', '#C62828');
  }

  function drawMonthly(el, rows, colors) {
    clear(el);
    if (!rows.length) return message(el, 'No orders match these filters.');
    const parse = d3.utcParse('%Y-%m');
    const data = sumBy(rows, (d) => d.ym).map((d) => ({ ...d, t: parse(d.key) })).sort((a, b) => a.t - b.t);
    const W = Math.max(280, el.clientWidth), H = 260, m = { t: 10, r: 14, b: 26, l: 56 };
    const x = d3.scaleUtc().domain(d3.extent(data, (d) => d.t)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([Math.min(0, d3.min(data, (d) => d.profit)), d3.max(data, (d) => d.revenue)]).nice()
      .range([H - m.b, m.t]);
    const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img')
      .attr('aria-label', 'Line chart of monthly revenue and profit');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`)
      .call(d3.axisBottom(x).ticks(Math.max(2, Math.floor(W / 90))).tickFormat(data.length > 13 ? d3.utcFormat('%b %Y') : d3.utcFormat('%b')))
      .call(styleAxis);
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(money).tickSize(-(W - m.l - m.r)))
      .call(styleAxis).call((g) => g.selectAll('.tick line').style('stroke', GRID)).call((g) => g.select('.domain').remove());
    if (y.domain()[0] < 0) svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(0)).attr('y2', y(0))
      .style('stroke', css('--cds-chart-reference', '#999'));
    const series = [['revenue', 'Revenue', colors[0]], ['profit', 'Profit', colors[1]]];
    for (const [key, , color] of series) {
      svg.append('path').datum(data).attr('fill', 'none').style('stroke', color).attr('stroke-width', 2)
        .attr('d', d3.line().x((d) => x(d.t)).y((d) => y(d[key])));
      if (data.length < 3) svg.append('g').selectAll('circle').data(data).join('circle')
        .attr('cx', (d) => x(d.t)).attr('cy', (d) => y(d[key])).attr('r', 4).style('fill', color);
    }
    const tip = tooltip(el);
    const guide = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', '#999').attr('stroke-dasharray', '3,3').attr('opacity', 0);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b)
      .attr('fill', 'transparent')
      .on('pointermove', (ev) => {
        const [px, py] = d3.pointer(ev);
        const i = d3.least(d3.range(data.length), (j) => Math.abs(x(data[j].t) - px));
        const d = data[i];
        guide.attr('x1', x(d.t)).attr('x2', x(d.t)).attr('opacity', 1);
        tip.show([d3.utcFormat('%B %Y')(d.t), `Revenue ${money2(d.revenue)}`, `Profit ${money2(d.profit)}`, `Orders ${int(d.orders)}`], x(d.t), py);
      })
      .on('pointerleave', () => { tip.hide(); guide.attr('opacity', 0); });
  }

  /** Horizontal bars. opts: {key, value, fmt, color, label, sort, limit, tipLines, height} */
  function drawBars(el, data, opts) {
    clear(el);
    if (!data.length) return message(el, 'No orders match these filters.');
    data = data.slice().sort(opts.sort || ((a, b) => b[opts.value] - a[opts.value])).slice(0, opts.limit || 99);
    const W = Math.max(260, el.clientWidth), bar = opts.barHeight || 22, gap = 6;
    const H = data.length * (bar + gap) + 26;
    const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', opts.label);
    // left margin from the widest label as drawn
    const probe = svg.append('g').selectAll('text').data(data).join('text').style('font-size', '12px').text((d) => d.key);
    const labelW = Math.min(W * 0.45, d3.max(probe.nodes(), (n) => n.getComputedTextLength()) || 80);
    probe.remove();
    const vals = data.map((d) => d[opts.value]);
    const lo = Math.min(0, d3.min(vals)), hi = Math.max(0, d3.max(vals));
    const m = { l: labelW + 12, r: 64 };
    const x = d3.scaleLinear().domain([lo, hi]).nice().range([m.l, W - m.r]);
    const y = d3.scaleBand().domain(data.map((d) => d.key)).range([0, H - 26]).paddingInner(gap / (bar + gap));
    const g = svg.append('g');
    g.selectAll('rect').data(data).join('rect')
      .attr('x', (d) => x(Math.min(0, d[opts.value]))).attr('y', (d) => y(d.key))
      .attr('width', (d) => Math.max(1, Math.abs(x(d[opts.value]) - x(0)))).attr('height', y.bandwidth())
      .style('fill', (d) => (d[opts.value] < 0 ? BAD : opts.color)).attr('rx', 2);
    g.selectAll('text.lbl').data(data).join('text').attr('class', 'lbl')
      .attr('x', m.l - 8).attr('y', (d) => y(d.key) + y.bandwidth() / 2).attr('dy', '0.35em').attr('text-anchor', 'end')
      .style('font-size', '12px').style('fill', css('--color-fg', '#222'))
      .text((d) => (d.key.length > 34 ? `${d.key.slice(0, 33)}…` : d.key));
    g.selectAll('text.val').data(data).join('text').attr('class', 'val')
      .attr('x', (d) => (d[opts.value] < 0 ? x(0) + 4 : x(d[opts.value]) + 4)).attr('y', (d) => y(d.key) + y.bandwidth() / 2)
      .attr('dy', '0.35em').style('font-size', '11px').style('fill', AXIS_TEXT).style('font-variant-numeric', 'tabular-nums')
      .text((d) => opts.fmt(d[opts.value]));
    if (lo < 0) g.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 0).attr('y2', H - 26).style('stroke', css('--cds-chart-reference', '#999'));
    svg.append('g').attr('transform', `translate(0,${H - 24})`).call(d3.axisBottom(x).ticks(Math.max(2, Math.floor((W - m.l) / 80))).tickFormat(opts.axisFmt || opts.fmt)).call(styleAxis);
    const tip = tooltip(el);
    g.selectAll('rect').on('pointermove', (ev, d) => {
      const [px, py] = d3.pointer(ev, el);
      tip.show(opts.tipLines(d), px, py);
    }).on('pointerleave', () => tip.hide());
  }

  function drawCategory(el, rows, colors) {
    drawBars(el, sumBy(rows, (d) => d.category), {
      value: 'revenue', fmt: money, color: colors[0], label: 'Bar chart of revenue by category',
      tipLines: (d) => [d.key, `Revenue ${money2(d.revenue)}`, `Profit ${money2(d.profit)}`, `Margin ${pct(d.margin)}`],
    });
  }

  function drawSubcategory(el, rows, colors) {
    drawBars(el, sumBy(rows, (d) => d.sub_category), {
      value: 'profit', fmt: money, color: colors[2] || colors[0], barHeight: 16, label: 'Bar chart of profit by sub-category; losses in red',
      tipLines: (d) => [d.key, `Profit ${money2(d.profit)}`, `Revenue ${money2(d.revenue)}`, `Margin ${pct(d.margin)}`],
    });
  }

  function drawDiscount(el, rows, colors) {
    const band = (v) => (v === 0 ? '1. No discount' : v <= 0.2 ? '2. 1–20%' : v <= 0.4 ? '3. 21–40%' : '4. Over 40%');
    const data = sumBy(rows, (d) => band(d.discount)).map((d) => ({ ...d, key: d.key.slice(3), order: d.key }));
    drawBars(el, data, {
      value: 'margin', fmt: pct, axisFmt: d3.format('.0%'), color: colors[0], label: 'Bar chart of profit margin by discount level',
      sort: (a, b) => d3.ascending(a.order, b.order),
      tipLines: (d) => [`Discount ${d.key}`, `Margin ${pct(d.margin)}`, `Profit ${money2(d.profit)}`, `Revenue ${money2(d.revenue)}`],
    });
  }

  function drawRegionReturns(el, rows, colors) {
    drawBars(el, sumBy(rows, (d) => d.region), {
      value: 'returnRate', fmt: pct, axisFmt: d3.format('.0%'), color: colors[1], label: 'Bar chart of return rate by region',
      tipLines: (d) => [d.key, `Return rate ${pct(d.returnRate)}`, `${int(d.returned)} of ${int(d.orders)} orders returned`],
    });
  }

  /** Top-10 table. kind: 'city' | 'customer' */
  function drawTop(tbody, rows, kind) {
    clear(tbody);
    const key = kind === 'city' ? (d) => d.city : (d) => d.customer;
    const data = sumBy(rows, key).sort((a, b) => b.revenue - a.revenue).slice(0, 10);
    if (!data.length) {
      const tr = tbody.insertRow(); const td = tr.insertCell(); td.colSpan = 4; td.textContent = 'No orders match these filters.';
      return;
    }
    for (const d of data) {
      const tr = tbody.insertRow();
      tr.dataset.key = d.key;
      [d.key, money2(d.revenue), money2(d.profit), int(d.orders)].forEach((v, i) => {
        const td = tr.insertCell();
        td.textContent = v;
        if (i > 0) td.className = 'sd-num';
        if (i === 2 && d.profit < 0) td.style.color = BAD;
      });
    }
  }

  /** Fill a <select> with an 'All' option + options. */
  function fillSelect(sel, values, allLabel, current, labels) {
    clear(sel);
    sel.appendChild(new Option(allLabel, ''));
    values.forEach((v, i) => sel.appendChild(new Option(labels ? labels[i] : v, v)));
    sel.value = current || '';
  }

  function options(all) {
    const uniq = (f) => Array.from(new Set(all.map(f))).sort(d3.ascending);
    return {
      year: uniq((d) => d.year).map(String), city: uniq((d) => d.city),
      category: uniq((d) => d.category), customer: uniq((d) => d.customer),
      month: MONTHS.map((_, i) => String(i + 1)), monthLabels: MONTHS,
    };
  }

  window.SD = { prepare, decode, applyFilters, kpis, options, fillSelect, describeFilters, EMPTY_FILTERS, FALLBACK,
    drawSentence, drawKpi, drawKpiChange, drawMonthly, drawCategory, drawSubcategory, drawDiscount,
    drawRegionReturns, drawTop, message, money, pct };
})();
