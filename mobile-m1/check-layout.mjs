import assert from "node:assert/strict";
import {stat} from "node:fs/promises";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";

const VIEWPORTS = [375, 393, 430];
const HEIGHT = 844;
const NETWORK_PROTOCOLS = new Set(["http:", "https:", "ws:", "wss:"]);

async function checkLayout(htmlPath) {
  const file = resolve(htmlPath);
  assert.ok((await stat(file)).isFile(), `HTML file not found: ${file}`);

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
  let context;
  const networkAttempts = [];

  try {
    context = await browser.newContext({
      viewport: {width: VIEWPORTS[0], height: HEIGHT},
      isMobile: true,
      serviceWorkers: "block"
    });
    const page = await context.newPage();
    page.on("request", request => {
      if (NETWORK_PROTOCOLS.has(new URL(request.url()).protocol)) {
        networkAttempts.push(request.url());
      }
    });
    page.on("websocket", socket => networkAttempts.push(socket.url()));
    await context.route("**/*", async route => {
      const url = route.request().url();
      if (NETWORK_PROTOCOLS.has(new URL(url).protocol)) {
        networkAttempts.push(url);
        await route.abort();
        return;
      }
      await route.continue();
    });
    assert.equal(typeof context.routeWebSocket, "function",
      "Playwright must support WebSocket routing to enforce offline mode");
    await context.routeWebSocket("**/*", route => {
      networkAttempts.push(route.url());
      route.close();
    });

    await page.goto(pathToFileURL(file).href, {waitUntil: "load"});

    for (const width of VIEWPORTS) {
      await page.setViewportSize({width, height: HEIGHT});
      const measurements = await page.evaluate(() => {
        const article = document.querySelector("article");
        const visible = element => {
          if (!element) return false;
          const rect = element.getBoundingClientRect();
          const style = getComputedStyle(element);
          return rect.width > 0 && rect.height > 0 &&
            style.visibility !== "hidden" && style.display !== "none" &&
            Number(style.opacity) !== 0;
        };
        const buttons = [...document.querySelectorAll("nav button")];
        return {
          article: article && {
            scrollWidth: article.scrollWidth,
            clientWidth: article.clientWidth
          },
          buttons: buttons.map(button => {
            const rect = button.getBoundingClientRect();
            return {width: rect.width, height: rect.height};
          }),
          homeContent: Object.fromEntries(
            [".brand", ".markets", ".graph", ".gauge"].map(selector => [
              selector,
              [...document.querySelectorAll(selector)].some(visible)
            ])
          )
        };
      });

      assert.ok(measurements.article, `${width}px: article is missing`);
      assert.ok(measurements.article.scrollWidth <= measurements.article.clientWidth,
        `${width}px: article has horizontal overflow`);
      assert.equal(measurements.buttons.length, 5,
        `${width}px: expected exactly five navigation buttons`);
      measurements.buttons.forEach((button, index) => {
        assert.ok(button.width >= 44 && button.height >= 44,
          `${width}px: navigation button ${index + 1} is smaller than 44×44px`);
      });
      for (const [selector, visible] of Object.entries(measurements.homeContent)) {
        assert.ok(visible, `${width}px: ${selector} must be visible on Home`);
      }
      assert.ok(await page.getByText("DEMO", {exact: true}).first().isVisible(),
        `${width}px: DEMO must be visible on Home`);

      let previousContent = await page.locator("article").innerText();
      for (let index = 0; index < 5; index++) {
        const buttons = page.locator("nav button");
        await buttons.nth(index).click();
        await page.waitForFunction(
          previous => document.querySelector("article")?.innerText !== previous,
          previousContent,
          {timeout: 3000}
        );
        previousContent = await page.locator("article").innerText();
      }
      await page.locator("nav button").first().click();
      for (const selector of [".brand", ".markets", ".graph", ".gauge"]) {
        assert.ok(await page.locator(selector).first().isVisible(),
          `${width}px: ${selector} is not visible after returning to Home`);
      }
      assert.ok(await page.getByText("DEMO", {exact: true}).first().isVisible(),
        `${width}px: DEMO is not visible after returning to Home`);
    }

    assert.deepEqual(networkAttempts, [], "the page attempted a network request");
    console.log(`PASS: ${file} at ${VIEWPORTS.join(", ")}px; five tabs; no network requests`);
  } finally {
    try {
      if (context) await context.close();
    } finally {
      await browser.close();
    }
  }
}

const [htmlPath, ...extraArgs] = process.argv.slice(2);
if (!htmlPath || extraArgs.length) {
  console.error("Usage: node mobile-m1/check-layout.mjs <path-to-html-file>");
  process.exitCode = 2;
} else {
  checkLayout(htmlPath).catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
