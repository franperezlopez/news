import assert from "node:assert/strict";
import test from "node:test";

import { registerWebMCP } from "./webmcp.js";

function createHarness() {
  const calls = [];
  let customViewActive = false;
  const item = {
    id: "item-1",
    assets: [{ alt: "Summary", tags: ["llm"] }],
  };
  const slide = { postId: item.id, assets: item.assets };
  const newsletter = {
    sections: [
      {
        name: "Models",
        items: [
          item,
        ],
      },
    ],
  };
  const adapter = {
    getSnapshot: () => ({ newsletter, currentSlide: slide, isAnimating: false }),
    getItem(id) {
      calls.push(["getItem", id]);
      return String(id) === item.id ? item : null;
    },
    next() {
      calls.push(["next"]);
      return false;
    },
    previous() {
      calls.push(["previous"]);
      return false;
    },
    filter(tag) {
      calls.push(["filter", tag]);
      if (customViewActive) {
        throw new Error("Filtering is unavailable in custom view");
      }
      if (tag === "missing") throw new Error("Tag not found: missing");
      return tag === undefined
        ? { filtered: false, tag: null, total: 1 }
        : { filtered: true, tag, total: 1 };
    },
    activateCustomView(ids) {
      calls.push(["activateCustomView", ids]);
      customViewActive = true;
      return {
        active: true,
        total: 1,
        ids: ["item-1"],
        ignoredIds: ids.filter(id => id !== "item-1"),
      };
    },
    deactivateCustomView() {
      calls.push(["deactivateCustomView"]);
      customViewActive = false;
      return { active: false };
    },
    showItem(id) {
      calls.push(["showItem", id]);
      return true;
    },
    getSelectedTags() {
      calls.push(["getSelectedTags"]);
      return { tags: ["anthropic", "llm"], filtering: true, softFilterTag: null, customViewActive };
    },
  };
  const tools = new Map();
  const modelContext = {
    async registerTool(tool) {
      tools.set(tool.name, tool);
    },
  };

  return { adapter, calls, modelContext, tools };
}

test("get reads item data without navigating", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(await harness.tools.get("get").execute({}));

  assert.equal(result.item.id, "item-1");
  assert.deepEqual(result.tags, ["llm"]);
  assert.deepEqual(harness.calls, [["getItem", "item-1"]]);
});

test("getItem returns an item by ID without navigating", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(
    await harness.tools.get("getItem").execute({ id: "item-1" }),
  );

  assert.equal(result.item.id, "item-1");
  assert.deepEqual(result.tags, ["llm"]);
  assert.deepEqual(harness.calls, [["getItem", "item-1"]]);
});

test("getSelectedTags returns the user's followed tags without side effects", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(
    await harness.tools.get("getSelectedTags").execute({}),
  );

  assert.deepEqual(result, {
    tags: ["anthropic", "llm"],
    filtering: true,
    softFilterTag: null,
    customViewActive: false,
  });
  assert.deepEqual(harness.calls, [["getSelectedTags"]]);
});

test("listItems returns lightweight item metadata without side effects", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(await harness.tools.get("listItems").execute({}));

  assert.deepEqual(result, {
    total: 1,
    items: [
      {
        id: "item-1",
        title: "",
        summary: "Summary",
        section: "models",
        tags: ["llm"],
      },
    ],
  });
  assert.deepEqual(harness.calls, []);
});

test("next navigates relative to the current slide", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(await harness.tools.get("next").execute({}));

  assert.equal(result.moved, false);
  assert.equal(result.item.id, "item-1");
  assert.deepEqual(result.tags, ["llm"]);
  assert.deepEqual(harness.calls, [["next"], ["getItem", "item-1"]]);
});

test("previous navigates relative to the current slide", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(await harness.tools.get("previous").execute({}));

  assert.equal(result.moved, false);
  assert.equal(result.item.id, "item-1");
  assert.deepEqual(result.tags, ["llm"]);
  assert.deepEqual(harness.calls, [["previous"], ["getItem", "item-1"]]);
});

test("filter enables a tag filter", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(
    await harness.tools.get("filter").execute({ tag: "llm" }),
  );

  assert.deepEqual(result, { filtered: true, tag: "llm", total: 1 });
  assert.deepEqual(harness.calls, [["filter", "llm"]]);
});

test("filter without a tag disables filtering", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(await harness.tools.get("filter").execute({}));

  assert.deepEqual(result, { filtered: false, tag: null, total: 1 });
  assert.deepEqual(harness.calls, [["filter", undefined]]);
});

test("filter reports an unknown tag without a fallback mutation", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  await assert.rejects(
    harness.tools.get("filter").execute({ tag: "missing" }),
    /Tag not found: missing/,
  );
  assert.deepEqual(harness.calls, [["filter", "missing"]]);
});

test("activateCustomView builds an ordered special issue", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(
    await harness.tools
      .get("activateCustomView")
      .execute({ ids: ["item-1", "missing"] }),
  );

  assert.equal(result.active, true);
  assert.deepEqual(result.ids, ["item-1"]);
  assert.deepEqual(result.ignoredIds, ["missing"]);
  assert.equal(result.item.id, "item-1");
  assert.deepEqual(harness.calls, [
    ["activateCustomView", ["item-1", "missing"]],
    ["getItem", "item-1"],
  ]);
});

test("filter is blocked while custom view is active", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);
  await harness.tools.get("activateCustomView").execute({ ids: ["item-1"] });

  await assert.rejects(
    harness.tools.get("filter").execute({ tag: "llm" }),
    /Filtering is unavailable in custom view/,
  );
});

test("deactivateCustomView restores the regular view", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);
  await harness.tools.get("activateCustomView").execute({ ids: ["item-1"] });
  harness.calls.length = 0;

  const result = JSON.parse(
    await harness.tools.get("deactivateCustomView").execute({}),
  );

  assert.equal(result.active, false);
  assert.equal(result.item.id, "item-1");
  assert.deepEqual(harness.calls, [
    ["deactivateCustomView"],
    ["getItem", "item-1"],
  ]);
});

test("show looks up the item and navigates exactly once", async () => {
  const harness = createHarness();
  await registerWebMCP(harness.modelContext, harness.adapter);

  const result = JSON.parse(
    await harness.tools.get("show").execute({ id: "item-1" }),
  );

  assert.equal(result.item.id, "item-1");
  assert.deepEqual(harness.calls, [
    ["getItem", "item-1"],
    ["showItem", "item-1"],
  ]);
});
