// Check a local build by default or supply the deployed site root as the first argument.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {resolve} = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

const base = process.argv[2] || pathToFileURL(resolve("target/docs") + "/").href;
const offline = base.startsWith("file:");
const url = file => new URL(file, base).href;
const samples = new Set();

async function fits(page) {
  assert(await page.locator("body").evaluate(async body => {
    await document.fonts.ready;
    return body.scrollWidth <= innerWidth + 1;
  }), page.url());
}

async function guide(page) {
  await page.goto(url("index.html"));
  await fits(page);
  const rows = page.locator(".catalog tbody tr");
  const names = new Set(await page.evaluate(() => window.entries.map(entry => entry.package)));
  assert.equal(await rows.count(), names.size);
  assert.doesNotMatch(await page.locator("main").innerText(), /perbase/i);
  for (const row of await rows.all()) {
    const name = await row.locator("td a code").textContent();
    assert(names.delete(name), name);
    assert.equal(await row.locator("a[download]").getAttribute("href"), "downloads/" + name + ".zip");
  }
  await page.click("#theme");
  assert.equal(await page.locator("#theme").getAttribute("aria-pressed"), "true");
  await page.click("#theme");
  if (await page.locator("#menu").isVisible()) await page.click("#menu");
  await page.locator("#nav").getByText("Binaries").click();
  await page.waitForURL("**/bins/index.html");
  assert(await page.locator('main a[href="perbase/index.html"]').isVisible());
  await fits(page);
  await page.click(".brand");
  await fits(page);
  assert(await page.locator("#package-filter").evaluate(input => {
    const ctx = document.createElement("canvas").getContext("2d");
    ctx.font = getComputedStyle(input).font;
    return input.clientWidth >= ctx.measureText(input.placeholder).width + 16;
  }), "Leave room for the search input's clear button");
  await page.fill("#package-filter", "No such package");
  assert.equal(await page.innerText("#package-count"), "0");
  await page.fill("#package-filter", "bstr");
  assert.equal(await page.innerText("#package-count"), "1");
  await page.locator(".catalog").getByText("bstr", {exact: true}).first().click();
  await page.waitForURL("**/packages/bstr/index.html");
  assert.equal(await page.locator(".package-links a[download]").getAttribute("download"), "bstr.zip");
  await page.keyboard.press("/");
  await page.keyboard.type("find");
  await page.keyboard.press("ArrowDown");
  assert.equal(await page.getAttribute("#query", "aria-activedescendant"), "result-1");
  await page.fill("#query", "");
  assert(await page.locator("#results").isHidden());
  assert.equal(await page.getAttribute("#query", "aria-activedescendant"), null);
  await page.keyboard.type("parse_u64");
  assert.equal(await page.locator("#result-0 code").textContent(), "bstr.parse_u64");
  await page.keyboard.press("Enter");
  await page.waitForURL("**/api.html#bstr.parse_u64");
  await fits(page);
  await page.locator('[id="bstr.parse_u64"] .src').click();
  await page.waitForURL("**/decimal.blood.html#L*");
  await fits(page);
}

async function comparison(page) {
  await page.goto(url("bench/results/2026-12-23/chr20/index.html"));
  assert.match(await page.title(), /Perbase on HG00157 chromosome 20/);
  const report = page.locator(".report-table");
  assert(await report.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
  const names = await report.locator("th").allTextContents();
  assert.equal(names.length, 7);
  assert.equal(await report.locator("tbody tr").count(), 4);
  for (const row of await report.locator("tbody tr").all()) {
    const labels = await row.locator("[data-engine]").evaluateAll(cells => cells.map(c => c.dataset.engine));
    assert.deepEqual(labels, names.slice(1));
  }
  await fits(page);
}

async function tables(page) {
  await page.goto(url("bench/results/index.html"));
  assert.equal(await page.inputValue("#suite"), "bstr");
  const suites = await page.locator("#bench-data").evaluate(n =>
    JSON.parse(n.textContent).map(t => [t.key, t.rows.length]));
  const rows = page.locator("#bench tbody tr");
  for (const [key, n] of suites) {
    await page.selectOption("#suite", key);
    await page.waitForFunction(key => document.querySelector("#view-link").hash === "#" + key, key);
    assert.equal(await rows.count(), n, key);
    const targets = await page.locator("#samples a, #method a").evaluateAll(links => links.map(a => a.href));
    assert(targets.length >= 2);
    for (const file of targets) {
      assert(file.startsWith(base), file);
      if (offline) assert(fs.existsSync(new URL(file)), file);
      else samples.add(file);
    }
    const metrics = await page.locator("#metric option").evaluateAll(options => options.map(o => o.value));
    if (metrics.length > 1) {
      for (const metric of metrics) {
        await page.selectOption("#metric", metric);
        assert(!/NaN|Infinity|undefined/.test(await rows.first().innerText()), key + " " + metric);
      }
    }
    await fits(page);
  }

  await page.goto(url("bench/results/index.html") + "#current?threads=32");
  await page.waitForFunction(() => document.querySelector("#budget").value === "32");
  assert.equal(await rows.count(), 7);
  assert.equal(await page.inputValue("#against"), "Zig");
  await page.click("#reset");
  assert.equal(await rows.count(), 29);
  assert.match(await page.innerText("#counts"), /Blood faster in 29 · 1 overlapping range/);
  await page.check("#overlap");
  assert.equal(await rows.count(), 1);
  assert.match(await rows.first().innerText(), /base-depth\s+16 threads/);
  assert.equal(await rows.first().locator("td small").count(), 2);
  assert.equal(await page.locator("#view-link").evaluate(a => a.hash), "#current?overlap=1");
  const exportTime = page.waitForEvent("download");
  await page.click("#export");
  const sample = fs.readFileSync(await (await exportTime).path(), "utf8").trim().split("\n");
  assert.equal(sample.length, 2);
  assert.match(sample[0], /"Blood min s","Blood max s","Zig min s","Zig max s","Time ranges overlap"/);
  assert.match(sample[1], /"true"$/);
  await page.check("#losses");
  assert.equal(await rows.count(), 0);
  await page.uncheck("#losses");
  await page.selectOption("#metric", "rss");
  assert(await page.locator("#overlap").isHidden());
  assert.equal(await rows.count(), 29);
  await fits(page);

  await page.click("#method a");
  await page.waitForURL("**/scaling/current/index.html");
  await fits(page);
  const report = page.locator("#elapsed-seconds + .report-table");
  assert.equal(await report.locator("tbody tr").count(), 29);
  await report.focus();
  assert(await report.evaluate(el => el === document.activeElement && el.tabIndex === 0));
  const fixed = await report.evaluate(container => {
    const headings = container.querySelectorAll("thead th");
    const positions = () => Array.from(headings).slice(0, 2).map(th => {
      const rect = th.getBoundingClientRect();
      return [rect.left, rect.top, rect.width];
    });
    const before = positions();
    container.scrollTo(container.scrollWidth, container.scrollHeight);
    return {before, after: positions(), top: container.scrollTop};
  });
  assert(fixed.top > 0 && fixed.before[0][2] >= 105);
  assert.deepEqual(fixed.after, fixed.before);
  await page.goto(url("bench/results/index.html"));
  await page.selectOption("#suite", "scaling");
  await page.waitForFunction(() => document.querySelector("#view-link").hash === "#scaling");
  await page.click("#method a");
  await page.locator('.explore a[href$="#scaling"]').click();
  await page.waitForURL("**/bench/results/index.html#scaling");
  assert.equal(await page.inputValue("#suite"), "scaling");
  const goose = page.locator("#scale-view").getByRole("button", {name: "Goose G3"});
  await goose.focus();
  await page.keyboard.press("Enter");
  assert.equal(await goose.getAttribute("aria-pressed"), "true");
  await page.selectOption("#against", "Goose G3");
  await page.selectOption("#metric", "rss");
  await page.fill("#workload", "base-depth -m");
  const link = await page.locator("#view-link").evaluate(a => a.href);
  await page.goto(url("index.html"));
  await page.goto(link);
  assert.equal(await rows.count(), 4);
  assert.equal(await page.inputValue("#against"), "Goose G3");
  assert.equal(await goose.getAttribute("aria-pressed"), "true");
  assert.match(await page.innerText("#units"), /MiB/);
  await page.selectOption("#budget", "32");
  assert.equal(await rows.count(), 1);
  const event = page.waitForEvent("download");
  await page.click("#export");
  const download = await event;
  assert.equal(download.suggestedFilename(), "scaling-rss.csv");
  const lines = fs.readFileSync(await download.path(), "utf8").trim().split("\n");
  assert.equal(lines.length, 2);
  assert.match(lines[1], /32 threads/);
  await page.fill("#workload", "no matching data");
  assert.equal(await rows.count(), 0);
  assert(await page.locator("#export").isDisabled());
  await page.click("#reset");
  assert.equal(await page.inputValue("#budget"), "");
  await fits(page);
}

async function main() {
  const browser = await chromium.launch();
  try {
    for (const width of [1360, 320]) {
      const page = await browser.newPage({viewport: {width, height: 850},
        colorScheme: width === 320 ? "dark" : "light", offline});
      page.setDefaultTimeout(offline ? 5000 : 15000);
      const errors = [];
      page.on("pageerror", error => errors.push(error.message));
      page.on("requestfailed", req => errors.push(req.url()));
      page.on("response", res => { if (res.status() >= 400) errors.push(res.url()); });
      await guide(page);
      await comparison(page);
      await tables(page);
      assert.deepEqual(errors, []);
      console.log("Documentation and benchmarks passed at", width, "px on", base);
      await page.close();
    }
    if (!offline) {
      const context = await browser.newContext();
      for (const file of samples) {
        const response = await context.request.head(file);
        assert(response.ok(), file);
      }
      console.log("Verified", samples.size, "linked reports and samples");
      await context.close();
    }
  } finally {
    await browser.close();
  }
}

main().catch(err => { console.error(err); process.exitCode = 1; });
