import assert from "node:assert/strict";
import {readFile, stat} from "node:fs/promises";
import {resolve} from "node:path";

const SNAPSHOT_ORIGIN = "http://mobile-m1.test";
const SNAPSHOT_URL = `${SNAPSHOT_ORIGIN}/index.html`;
const STORAGE_ERROR = /storage|speicher|securityerror/i;

async function createOfflinePage(
  browser,
  html,
  externalAttempts,
  {blockStorage = false, storageErrors} = {}
) {
  const context = await browser.newContext({
    viewport: {width: 393, height: 844},
    isMobile: true,
    serviceWorkers: "block"
  });
  await context.route("**/*", async route => {
    const url = new URL(route.request().url());
    if (url.origin !== SNAPSHOT_ORIGIN) {
      externalAttempts.push(url.href);
      await route.abort();
      return;
    }
    if (url.pathname === "/index.html") {
      await route.fulfill({contentType: "text/html; charset=utf-8", body: html});
      return;
    }
    await route.fulfill({status: 404, body: ""});
  });
  assert.equal(typeof context.routeWebSocket, "function",
    "Playwright must support WebSocket routing to enforce offline mode");
  await context.routeWebSocket("**/*", route => {
    const url = new URL(route.url());
    if (url.origin !== SNAPSHOT_ORIGIN) externalAttempts.push(url.href);
    route.close();
  });

  const page = await context.newPage();
  if (storageErrors) {
    page.on("dialog", async dialog => {
      storageErrors.push(dialog.message);
      await dialog.dismiss();
    });
    page.on("pageerror", error => storageErrors.push(error.message));
    page.on("console", message => {
      if (message.type() === "error") storageErrors.push(message.text());
    });
  }
  if (blockStorage) {
    await page.addInitScript(() => {
      Object.defineProperty(window, "localStorage", {
        configurable: true,
        get() {
          throw new DOMException("Storage access blocked", "SecurityError");
        }
      });
    });
  }
  page.on("request", request => {
    if (new URL(request.url()).origin !== SNAPSHOT_ORIGIN) {
      externalAttempts.push(request.url());
    }
  });
  await page.goto(SNAPSHOT_URL, {waitUntil: "load"});
  return {context, page};
}

async function openBots(page) {
  const navigation = page.locator("nav button");
  assert.ok(await navigation.count() > 1, "navigation must include the Bots tab");
  await navigation.nth(1).click();
  await page.waitForFunction(() =>
    document.querySelector("nav button[aria-pressed='true']") ===
    document.querySelectorAll("nav button")[1]
  );
}

async function checkFavorites(htmlPath) {
  const file = resolve(htmlPath);
  assert.ok((await stat(file)).isFile(), `HTML file not found: ${file}`);
  const html = await readFile(file, "utf8");

  let playwright;
  try {
    playwright = await import("playwright");
  } catch {
    throw new Error("Playwright is not available in this Node.js environment.");
  }

  const browser = await playwright.chromium.launch({
    headless: true,
    ...(process.env.CHROME_BIN ? {executablePath: process.env.CHROME_BIN} : {})
  });
  const externalAttempts = [];
  let normalContext;
  let blockedContext;

  try {
    const normal = await createOfflinePage(browser, html, externalAttempts);
    normalContext = normal.context;
    const {page} = normal;

    await openBots(page);
    const star = page.locator("button[data-star]").first();
    assert.ok(await star.count() > 0, "Bots must expose a button[data-star] favorite control");
    assert.equal(await star.getAttribute("aria-pressed"), "false",
      "the first bot must initially be absent from favorites");
    await star.click();
    await page.waitForFunction(() =>
      document.querySelector("button[data-star]")?.getAttribute("aria-pressed") === "true"
    );

    await page.reload({waitUntil: "load"});
    await openBots(page);
    assert.equal(await page.locator("button[data-star]").first().getAttribute("aria-pressed"), "true",
      "the favorite must persist after reload");

    await page.locator("nav button").nth(0).click();
    const privacy = page.locator("#privacy");
    assert.equal(await privacy.count(), 1, "Home must expose the #privacy control");
    const amount = page.locator("article h1");
    const visibleAmount = await amount.innerText();
    await privacy.click();
    const maskedAmount = await amount.innerText();
    assert.notEqual(maskedAmount, visibleAmount, "privacy mode must hide the Home balance");
    assert.match(maskedAmount, /[•●*]/, "privacy mode must visibly mask the Home balance");

    const storageErrors = [];
    const blocked = await createOfflinePage(browser, html, externalAttempts, {
      blockStorage: true,
      storageErrors
    });
    blockedContext = blocked.context;
    let visibleText = await blocked.page.locator("body").innerText();
    if (!STORAGE_ERROR.test([...storageErrors, visibleText].join("\n"))) {
      await openBots(blocked.page);
      await blocked.page.locator("button[data-star]").first().click();
      visibleText = await blocked.page.locator("body").innerText();
    }
    assert.ok(
      STORAGE_ERROR.test([...storageErrors, visibleText].join("\n")),
      "a blocked localStorage access must surface a storage error"
    );

    assert.deepEqual(externalAttempts, [], "the test page attempted a live network request");
    console.log(`PASS: ${file}; favorite persists after reload; Home privacy masks balances; blocked storage is reported; no live requests`);
  } finally {
    try {
      if (blockedContext) await blockedContext.close();
    } finally {
      try {
        if (normalContext) await normalContext.close();
      } finally {
        await browser.close();
      }
    }
  }
}

const [htmlPath, ...extraArgs] = process.argv.slice(2);
if (!htmlPath || extraArgs.length) {
  console.error("Usage: node mobile-m1/check-favorites.mjs <path-to-html-file>");
  process.exitCode = 2;
} else {
  checkFavorites(htmlPath).catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
