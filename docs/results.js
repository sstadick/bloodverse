(() => {
  const el = id => document.getElementById(id);
  const root = el("bench");
  if (!root) return;
  const tables = JSON.parse(el("bench-data").textContent);
  const suite = el("suite");
  const against = el("against");
  const metric = el("metric");
  const filter = el("workload");
  const budget = el("budget");
  const order = el("order");
  const losses = el("losses");
  const overlap = el("overlap");
  const sections = el("sections");
  const format = new Intl.NumberFormat("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const ratioText = n => n > 0.995 && n < 1.005 ? n.toFixed(4) + "×" :
    n < 0.01 ? "<0.01×" : format.format(n) + "×";
  let selected = "All";
  let data;
  let scaleEngine = 0;

  function node(tag, text, className) {
    const item = document.createElement(tag);
    if (text !== null) item.textContent = text;
    if (className) item.className = className;
    return item;
  }

  function bar(ratio) {
    const pos = Math.max(-1, Math.min(1, Math.log2(ratio) / 3));
    const track = node("span", null, "track");
    const fill = node("span", null, pos >= 0 ? "better" : "worse");
    track.setAttribute("aria-hidden", "true");
    fill.style.width = Math.abs(pos * 50) + "%";
    fill.style.left = (pos >= 0 ? 50 : 50 + 50 * pos) + "%";
    track.append(fill);
    return track;
  }

  function scalingView(matches, unit) {
    const view = el("scale-view");
    view.hidden = !data.rows[0].threads || !matches.length;
    if (view.hidden) return;
    const groups = new Map();
    const budgets = new Set();
    for (const {row, values} of matches) {
      budgets.add(row.threads);
      if (!groups.has(row.label)) groups.set(row.label, new Map());
      groups.get(row.label).set(row.threads, values[scaleEngine]);
    }
    if (budgets.size < 2) { view.hidden = true; return; }
    const title = node("div", null, "scale-head");
    title.append(node("strong", "Thread scaling · " + (metric.value === "cpu" ? "CPU s" : unit)));
    for (const [i, engine] of data.engines.entries()) {
      const button = node("button", engine);
      button.type = "button";
      button.setAttribute("aria-pressed", String(i === scaleEngine));
      button.addEventListener("click", () => {
        scaleEngine = i;
        viewLink();
        scalingView(matches, unit);
        view.querySelectorAll("button")[i].focus();
      });
      title.append(button);
    }
    const table = node("div", null, "scale-grid");
    table.setAttribute("role", "table");
    table.setAttribute("aria-label", data.engines[scaleEngine] + " by thread count");
    const columns = [...budgets].sort((a, b) => a - b);
    table.style.setProperty("--columns", columns.length);
    function addLine(label, values) {
      const line = node("div", null, "scale-line");
      line.setAttribute("role", "row");
      const name = node("span", label);
      name.setAttribute("role", values ? "rowheader" : "columnheader");
      line.append(name);
      const nums = values ? [...values.values()] : [];
      const gain = metric.value === "speedup" || metric.value === "rate";
      const best = gain ? Math.max(...nums) : Math.min(...nums);
      for (const t of columns) {
        const v = values?.get(t);
        const decimals = metric.value === "time" ? 3 : metric.value === "rss" ? 1 : 2;
        const text = values ? v === undefined ? "—" : v.toFixed(decimals) : String(t);
        const cell = node("span", text);
        cell.setAttribute("role", values ? "cell" : "columnheader");
        if (v !== undefined) {
          if (v === best && nums.length > 1) cell.classList.add("best");
          cell.style.setProperty("--amount", v / Math.max(...nums) * 100 + "%");
          cell.title = data.engines[scaleEngine] + " · " + t + " thread" + (t === 1 ? "" : "s") +
            " · " + v.toPrecision(6) + " " + unit;
        }
        line.append(cell);
      }
      table.append(line);
    }
    addLine("Threads");
    for (const [label, values] of groups) addLine(label, values);
    const key = node("small", "Bars use each row’s largest value. Bold marks the best among the displayed thread counts.");
    view.replaceChildren(title, table, key);
  }

  function exportRows(matches, unit, peer, indexes) {
    const ranges = metric.value === "time" && data.rows[0].low;
    const compared = indexes.slice(0, 2);
    const columns = ranges ? [...compared.flatMap(i =>
      [data.engines[i] + " min " + unit, data.engines[i] + " max " + unit]), "Time ranges overlap"] : [];
    const records = [["Group", "Workload", "Detail", "Threads", "Metric", "Unit",
      ...indexes.map(i => data.engines[i]), "Compare with", "Ratio favoring " + data.engines[0], "Report", ...columns]];
    for (const {row, values, ratio, intersects} of matches) {
      const extra = ranges ? [...compared.flatMap(i => [row.low[i], row.high[i]]), intersects] : [];
      records.push([row.section, row.label, row.detail, row.threads ?? "", metric.value, unit,
        ...indexes.map(i => values[i]), peer, ratio, row.raw, ...extra]);
    }
    const quote = x => '"' + String(x).replaceAll('"', '""') + '"';
    const csv = records.map(row => row.map(quote).join(",") + "\r\n").join("");
    const link = node("a", null);
    link.download = data.key + "-" + metric.value + ".csv";
    link.href = URL.createObjectURL(new Blob([csv], {type: "text/csv;charset=utf-8"}));
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  const choices = {metric, vs: against, threads: budget, order};

  function viewLink() {
    const params = new URLSearchParams();
    for (const [key, control] of Object.entries(choices)) {
      if (control.selectedIndex > 0) params.set(key, control.value);
    }
    if (selected !== "All") params.set("group", selected);
    if (filter.value) params.set("q", filter.value);
    if (losses.checked) params.set("losses", "1");
    if (overlap.checked) params.set("overlap", "1");
    if (scaleEngine) params.set("chart", data.engines[scaleEngine]);
    const query = params.toString();
    el("view-link").href = "#" + data.key + (query ? "?" + query : "");
  }

  function render() {
    const ranges = metric.value === "time" && data.rows[0].low;
    el("overlap-choice").hidden = !ranges;
    if (!ranges) overlap.checked = false;
    viewLink();
    const memory = metric.value === "rss";
    const gain = metric.value === "speedup" || metric.value === "rate";
    const cpu = metric.value === "cpu";
    const size = metric.value === "size";
    const rate = metric.value === "rate";
    const unit = memory ? "MiB" : size ? "MB" : rate ? "MB/s" : gain ? "×" : cpu ? "s" : data.unit;
    const primary = data.engines[0];
    const peer = against.value;
    const peerIndex = data.engines.indexOf(peer);
    const indexes = [0, peerIndex, ...data.engines.map((_, i) => i).filter(i => i && i !== peerIndex)];
    const words = filter.value.trim().toLowerCase().split(/\s+/);
    const matches = [];
    for (const row of data.rows) {
      if (selected !== "All" && selected !== row.section) continue;
      if (budget.value && Number(budget.value) !== row.threads) continue;
      const tokens = [row.section, row.label, row.detail].join(" ").toLowerCase();
      if (!words.every(word => tokens.includes(word))) continue;
      const values = metric.value === "time" ? row.values : row[metric.value];
      const ratio = gain ? values[0] / values[peerIndex] : values[peerIndex] / values[0];
      const intersects = ranges && row.low[0] <= row.high[peerIndex] && row.low[peerIndex] <= row.high[0];
      if (overlap.checked && !intersects) continue;
      if (!losses.checked || ratio < 1) matches.push({row, values, ratio, intersects});
    }
    scalingView(matches, unit);
    if (order.value === "low") matches.sort((a, b) => a.ratio - b.ratio);
    if (order.value === "high") matches.sort((a, b) => b.ratio - a.ratio);
    if (order.value === "cost") matches.sort((a, b) => b.values[0] - a.values[0]);
    el("export").disabled = !matches.length;
    el("export").onclick = () => exportRows(matches, unit, peer, indexes);
    for (const option of sections.children) option.setAttribute("aria-pressed", String(option.value === selected));
    losses.nextElementSibling.textContent = primary + (rate ? " slower" : gain ? " scales less" : memory || cpu || size ? " uses more" : " slower");
    el("order").querySelector('[value="cost"]').textContent = rate ? "Highest throughput first" : gain ? "Highest speedup first" : "Highest Blood cost first";
    el("counts").textContent = matches.length + " of " + data.rows.length + " workloads";
    if (matches.length) {
      const avg = Math.exp(matches.reduce((s, item) => s + Math.log(item.ratio), 0) / matches.length);
      el("counts").append(node("span", "Geometric mean " + ratioText(avg)));
      if (ranges) {
        const faster = matches.filter(m => m.ratio > 1).length;
        const n = matches.filter(m => m.intersects).length;
        el("counts").append(node("span", primary + " faster in " + faster + " · " + n +
          (n === 1 ? " overlapping range" : " overlapping ranges")));
      }
    }
    const quantity = rate ? "Decoded TSV in MB/s, including input and formatting. Higher is better" :
      size ? "Output size in decimal MB" : gain ? "Speedup over each program’s 1-thread time. Higher is better" :
      (memory ? "Peak RSS" : cpu ? "User plus system CPU time" : "Time") + " in " + unit;
    el("units").textContent = quantity + ". Ratios above 1 favor " + primary + ". Bars center on 1× and stop at ⅛× or 8×.";
    if (ranges) el("units").append(" Overlapping ranges show both programs’ minimum and maximum times below their medians.");
    const header = node("tr", null);
    header.append(node("th", "Workload"));
    for (const [i, col] of indexes.entries()) {
      header.append(node("th", data.engines[col], i >= 2 ? "extra" : ""));
    }
    header.append(node("th", gain ? primary + " / " + peer : peer + " / " + primary, "ratio"));
    root.querySelector("thead").replaceChildren(header);
    const fragment = document.createDocumentFragment();
    const sources = new Set();
    for (const {row, values, ratio, intersects} of matches) {
      const line = node("tr", null);
      const label = node("th", row.label);
      label.scope = "row";
      label.append(node("small", row.detail));
      line.append(label);
      const best = gain ? Math.max(...values) : Math.min(...values);
      for (const [i, col] of indexes.entries()) {
        const n = values[col];
        const amount = gain && !rate ? ratioText(n) : unit === "s" && !cpu ? n.toFixed(3) :
          n < 0.1 ? n.toPrecision(3) : format.format(n);
        const cell = node("td", amount, i >= 2 ? "extra" : "");
        cell.title = data.engines[col] + " · " + n.toPrecision(7) + " " + unit;
        if (row.low && metric.value === "time") cell.title += " · Range " + row.low[col].toFixed(3) + "–" + row.high[col].toFixed(3) + " " + unit;
        if (intersects && i < 2) cell.append(node("small", row.low[col].toFixed(3) + "–" + row.high[col].toFixed(3)));
        if (n === best) cell.classList.add("best");
        line.append(cell);
      }
      const box = node("td", ratioText(ratio), "ratio");
      box.append(bar(ratio));
      line.append(box);
      sources.add(row.raw);
      for (const earlier of row.history || []) sources.add(earlier);
      fragment.append(line);
    }
    root.querySelector("tbody").replaceChildren(fragment);
    el("empty").hidden = matches.length !== 0;
    if (matches.length) for (const file of data.sources || []) sources.add(file);
    const samples = el("samples");
    samples.replaceChildren();
    if (sources.size) samples.append(node("strong", "Raw reports"));
    for (const file of sources) {
      const name = file.split("/").pop();
      const prefix = file.includes("/baseline/") ? "Earlier " : file.includes("/queues/") ? "Queues " :
        file.includes("/decimal/") ? "Decimal " : file.includes("/readers/") ? "Readers " : "";
      const a = node("a", prefix + name);
      a.href = file;
      a.download = "";
      samples.append(a);
    }
  }

  function reset() {
    selected = "All";
    losses.checked = false;
    overlap.checked = false;
    filter.value = "";
    budget.value = "";
    order.value = "file";
    render();
  }

  function selectSuite(params) {
    data = tables.find(t => t.key === suite.value) || tables[0];
    suite.value = data.key;
    scaleEngine = Math.max(0, data.engines.indexOf(params.get("chart")));
    against.replaceChildren(...data.engines.slice(1).map(name => new Option(name, name)));
    const options = [new Option("Time", "time")];
    if (data.rows[0].rss) options.push(new Option("Peak RSS", "rss"));
    if (data.rows.every(r => r.cpu?.every(n => n > 0))) options.push(new Option("CPU time", "cpu"));
    if (data.rows.every(r => r.speedup)) options.push(new Option("Speedup", "speedup"));
    if (data.rows.every(r => r.rate)) options.push(new Option("TSV throughput", "rate"));
    if (data.rows.every(r => r.size)) options.push(new Option("Output size", "size"));
    metric.replaceChildren(...options);
    metric.disabled = options.length === 1;
    metric.value = "time";
    const report = node("a", "Read report ↗");
    report.href = data.report;
    el("method").replaceChildren(data.description + " ", report);
    const threads = [...new Set(data.rows.map(row => row.threads).filter(Boolean))].sort((a, b) => a - b);
    el("thread-choice").hidden = threads.length < 2;
    budget.replaceChildren(new Option("All", ""), ...threads.map(t => new Option(t, t)));
    const groups = new Set(data.rows.map(row => row.section));
    sections.replaceChildren();
    if (groups.size > 1) {
      for (const label of ["All", ...groups]) {
        const button = node("button", label);
        button.type = "button";
        button.value = label;
        button.addEventListener("click", () => { selected = label; render(); });
        sections.append(button);
      }
    }
    for (const [key, control] of Object.entries(choices)) {
      const value = params.get(key);
      if ([...control.options].some(option => option.value === value)) control.value = value;
      else control.selectedIndex = 0;
    }
    selected = groups.has(params.get("group")) ? params.get("group") : "All";
    losses.checked = params.get("losses") === "1";
    overlap.checked = params.get("overlap") === "1";
    filter.value = params.get("q") || "";
    render();
  }

  function fromHash() {
    const [key, query] = location.hash.slice(1).split("?", 2);
    if (tables.some(t => t.key === key)) suite.value = key;
    else if (key && data) return;
    else suite.value = tables[0].key;
    selectSuite(new URLSearchParams(query));
  }
  suite.addEventListener("change", () => { location.hash = suite.value; });
  window.addEventListener("hashchange", fromHash);
  filter.addEventListener("input", render);
  for (const control of [metric, against, order, losses, overlap, budget]) control.addEventListener("change", render);
  el("reset").addEventListener("click", reset);
  fromHash();
})();
